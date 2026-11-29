#!/usr/bin/env python3
"""Inspect the stock vendor_boot (and optionally boot) BEFORE the long OrangeFox build.

Fails fast on things that would make the final vendor_boot_a.img unusable and warns about
every place where the device tree disagrees with what the stock images actually contain.
Writes a short Markdown report (for the GitHub step summary) if --report is given.
"""
import argparse
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

AVB_MAGIC = b"AVBf"
AVB_FOOTER_SIZE = 64


def unpack(image, unpacker):
    with tempfile.TemporaryDirectory(prefix="x6876-probe-") as out:
        res = subprocess.run(
            [sys.executable, str(unpacker), "--boot_img", str(image), "--out", out,
             "--format=mkbootimg"],
            check=True, text=True, capture_output=True)
        args = shlex.split(res.stdout.strip())
        frag_sizes = {}
        for i, tok in enumerate(args):
            if tok == "--vendor_ramdisk_fragment":
                p = Path(args[i + 1])
                frag_sizes[p.name] = p.stat().st_size
        return args, frag_sizes


def to_dict(args):
    """--key value pairs -> {key: [values]}; flags without value map to ['']."""
    out = {}
    i = 0
    while i < len(args):
        tok = args[i]
        if tok.startswith("--"):
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                out.setdefault(tok[2:], []).append(args[i + 1])
                i += 2
                continue
            out.setdefault(tok[2:], []).append("")
        i += 1
    return out


def first(d, key):
    v = d.get(key)
    return v[0] if v else None


def board_config_values(path):
    wanted = ["BOARD_BOOT_HEADER_VERSION", "BOARD_KERNEL_PAGESIZE", "BOARD_KERNEL_BASE",
              "BOARD_KERNEL_OFFSET", "BOARD_RAMDISK_OFFSET", "BOARD_TAGS_OFFSET",
              "BOARD_DTB_OFFSET", "BOARD_KERNEL_CMDLINE"]
    found = {}
    for line in path.read_text().splitlines():
        m = re.match(r"^\s*(\w+)\s*[:+]?=\s*(.*?)\s*$", line)
        if m and m.group(1) in wanted:
            found[m.group(1)] = m.group(2)
    return found


def same_number(a, b):
    try:
        return int(a, 0) == int(b, 0)
    except (TypeError, ValueError):
        return a == b


def has_avb_footer(image):
    size = image.stat().st_size
    with image.open("rb") as f:
        f.seek(max(0, size - AVB_FOOTER_SIZE))
        return f.read(4) == AVB_MAGIC


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendor-boot", required=True, type=Path)
    ap.add_argument("--boot", type=Path)
    ap.add_argument("--mkbootimg", required=True, type=Path)
    ap.add_argument("--board-config", required=True, type=Path)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args()

    unpacker = a.mkbootimg / "unpack_bootimg.py"
    if not unpacker.is_file():
        raise FileNotFoundError("mkbootimg checkout is incomplete")

    lines, errors = [], []

    def note(msg):
        print(msg)
        lines.append(f"- {msg}")

    def warn(msg):
        print(f"::warning::{msg}")
        lines.append(f"- WARNING: {msg}")

    def fail(msg):
        print(f"::error::{msg}")
        lines.append(f"- ERROR: {msg}")
        errors.append(msg)

    # ---- stock vendor_boot ------------------------------------------------------------
    vb_args, vb_frags = unpack(a.vendor_boot, unpacker)
    vb = to_dict(vb_args)
    vb_size = a.vendor_boot.stat().st_size
    note(f"stock vendor_boot: {vb_size} bytes, header v{first(vb, 'header_version')}")

    if first(vb, "header_version") != "4":
        fail("stock vendor_boot is not header v4; repack_vendor_boot.py assumes v4")

    types = vb.get("ramdisk_type", [])
    names = vb.get("ramdisk_name", [])
    pairs = list(zip(types, names))
    note(f"ramdisk fragments (type,name): {pairs}")
    if pairs.count(("2", "recovery")) != 1:
        fail("stock vendor_boot must hold exactly one type=2/name=recovery fragment "
             f"(found {pairs.count(('2', 'recovery'))}); the repack replaces only that one")
    for name, size in vb_frags.items():
        note(f"fragment file {name}: {size} bytes")

    if has_avb_footer(a.vendor_boot):
        note("stock vendor_boot carries an AVB footer. The rebuilt image keeps the stock size "
             "but cannot carry a valid signature, so flash vbmeta with verification disabled "
             "(fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img) "
             "or the device will refuse to boot it.")
    else:
        note("stock vendor_boot has no AVB footer")

    # ---- compare with BoardConfig.mk --------------------------------------------------
    cfg = board_config_values(a.board_config)
    checks = [
        ("BOARD_BOOT_HEADER_VERSION", "header_version"),
        ("BOARD_KERNEL_PAGESIZE", "pagesize"),
        ("BOARD_KERNEL_BASE", "base"),
        ("BOARD_KERNEL_OFFSET", "kernel_offset"),
        ("BOARD_RAMDISK_OFFSET", "ramdisk_offset"),
        ("BOARD_TAGS_OFFSET", "tags_offset"),
        ("BOARD_DTB_OFFSET", "dtb_offset"),
    ]
    for var, key in checks:
        want, have = cfg.get(var), first(vb, key)
        if want is None or have is None:
            continue
        if not same_number(want, have):
            warn(f"{var}={want} in BoardConfig.mk but stock vendor_boot has {key}={have}")
    stock_cmd = (first(vb, "vendor_cmdline") or "").strip()
    cfg_cmd = cfg.get("BOARD_KERNEL_CMDLINE", "").strip()
    if cfg_cmd and stock_cmd and cfg_cmd not in stock_cmd:
        warn(f"BOARD_KERNEL_CMDLINE '{cfg_cmd}' is not in stock vendor cmdline '{stock_cmd}'")
    note("the final image reuses the stock header, dtb, bootconfig and cmdline verbatim, "
         "so BoardConfig.mk only has to produce a good recovery fragment")

    # ---- stock boot (optional) --------------------------------------------------------
    if a.boot:
        b_args, _ = unpack(a.boot, unpacker)
        b = to_dict(b_args)
        note(f"stock boot: {a.boot.stat().st_size} bytes, header v{first(b, 'header_version')}, "
             f"os_version={first(b, 'os_version')}, patch_level={first(b, 'os_patch_level')}")
        if first(b, "header_version") != first(vb, "header_version"):
            warn("boot and vendor_boot header versions differ")
        if first(b, "cmdline"):
            note(f"stock boot cmdline: {first(b, 'cmdline')}")
        patch = first(b, "os_patch_level")
        if patch:
            note(f"stock security patch is {patch} (BoardConfig.mk PLATFORM_SECURITY_PATCH "
                 "is only a build-time value; the recovery reads the real one at runtime)")
        if has_avb_footer(a.boot):
            note("stock boot has an AVB footer (kernel is untouched by this build)")

    if a.report:
        a.report.write_text("## Stock image probe\n" + "\n".join(lines) + "\n")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
