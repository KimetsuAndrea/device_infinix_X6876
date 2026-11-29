#!/usr/bin/env python3
"""Replace only stock vendor_boot's RECOVERY fragment with OrangeFox's fragment.

The stock PLATFORM/other fragments, DTB, bootconfig, fragment order/types/names and
header arguments are retained. Recovery is recompressed as legacy LZ4, and the
finished image is padded (never truncated) to the stock image's exact byte size.
"""
import argparse
import hashlib
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd, stdout=None):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, stdout=stdout)


def unpack(image, destination, unpacker):
    destination.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [sys.executable, str(unpacker), "--boot_img", str(image),
         "--out", str(destination), "--format=mkbootimg"],
        check=True, text=True, capture_output=True,
    )
    args = shlex.split(result.stdout.strip())
    if not args:
        raise RuntimeError(f"No mkbootimg arguments returned for {image}")
    return args


def fragments_from_args(args):
    current_type = current_name = None
    found = []
    for index, token in enumerate(args):
        if token == "--ramdisk_type":
            current_type = args[index + 1]
        elif token == "--ramdisk_name":
            current_name = args[index + 1]
        elif token == "--vendor_ramdisk_fragment":
            found.append((current_type, current_name, Path(args[index + 1]), index + 1))
    return found


def recovery_fragment(args):
    found = [item for item in fragments_from_args(args)
             if item[0] == "2" and item[1] == "recovery"]
    if len(found) != 1:
        raise RuntimeError(
            "Expected exactly one type=2/name=recovery fragment; found " + str(len(found))
        )
    return found[0]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def magic(path):
    with path.open("rb") as stream:
        return stream.read(4)


def decompress(source, destination):
    signature = magic(source)
    if signature[:2] == bytes.fromhex("1f8b"):
        command = ["gzip", "-dc", str(source)]
    elif signature in (bytes.fromhex("02214c18"), bytes.fromhex("04224d18")):
        command = ["lz4", "-d", "-c", str(source)]
    elif signature.startswith(b"07070"):
        destination.write_bytes(source.read_bytes())
        return
    else:
        raise RuntimeError(f"Unknown OrangeFox recovery fragment magic: {signature.hex()}")
    with destination.open("wb") as output:
        run(command, stdout=output)


def drop_from_cpio(source, destination, prefixes):
    """Copy a newc cpio, omitting entries equal to or under any of `prefixes`.

    Entries are copied byte-for-byte, so uid/gid/mode/xattr-free metadata is preserved.
    """
    data = source.read_bytes()
    prefixes = [p.strip("/") for p in prefixes]
    out = bytearray()
    pos = dropped = dropped_bytes = 0
    while True:
        if data[pos:pos + 6] != b"070701":
            raise RuntimeError(f"Not a newc cpio at offset {pos}")
        filesize = int(data[pos + 54:pos + 62], 16)
        namesize = int(data[pos + 94:pos + 102], 16)
        name = data[pos + 110:pos + 110 + namesize - 1].decode()
        name_end = (pos + 110 + namesize + 3) & ~3
        end = (name_end + filesize + 3) & ~3
        if name == "TRAILER!!!":
            out += data[pos:end]
            break
        norm = name.lstrip("./")
        if any(norm == p or norm.startswith(p + "/") for p in prefixes):
            dropped += 1
            dropped_bytes += filesize
        else:
            out += data[pos:end]
        pos = end
    out += b"\0" * (-len(out) % 512)
    destination.write_bytes(out)
    print(f"Dropped {dropped} entries, {dropped_bytes} bytes uncompressed from recovery ramdisk")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drop", action="append", default=[],
                        help="path (relative to ramdisk root) to remove from the OrangeFox ramdisk; repeatable")
    parser.add_argument("--stock", required=True, type=Path)
    parser.add_argument("--built", required=True, type=Path)
    parser.add_argument("--mkbootimg", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    unpacker = args.mkbootimg / "unpack_bootimg.py"
    mkbootimg = args.mkbootimg / "mkbootimg.py"
    if not args.stock.is_file() or not args.built.is_file():
        raise FileNotFoundError("Stock or OrangeFox vendor_boot image is missing")
    if not unpacker.is_file() or not mkbootimg.is_file():
        raise FileNotFoundError("mkbootimg checkout is incomplete")

    stock_size = args.stock.stat().st_size
    with tempfile.TemporaryDirectory(prefix="x6876-vendorboot-") as temp_name:
        temp = Path(temp_name)
        stock_dir, built_dir = temp / "stock", temp / "built"
        stock_args = unpack(args.stock, stock_dir, unpacker)
        built_args = unpack(args.built, built_dir, unpacker)

        stock_rec_type, stock_rec_name, stock_rec_path, stock_rec_arg = recovery_fragment(stock_args)
        _, _, built_rec_path, _ = recovery_fragment(built_args)
        stock_fragments = fragments_from_args(stock_args)
        keep = [f for f in stock_fragments if f[3] != stock_rec_arg]
        print(f"Stock image size: {stock_size} bytes")
        print(f"Stock fragments: {len(stock_fragments)}; preserving {len(keep)} non-recovery fragment(s)")

        cpio = temp / "orangefox-recovery.cpio"
        decompress(built_rec_path, cpio)
        if args.drop:
            trimmed = temp / "orangefox-recovery.trimmed.cpio"
            drop_from_cpio(cpio, trimmed, args.drop)
            cpio = trimmed
        lz4_recovery = temp / "orangefox-recovery.legacy.lz4"
        with lz4_recovery.open("wb") as output:
            run(["lz4", "-l", "-12", "-c", str(cpio)], stdout=output)
        if magic(lz4_recovery) != bytes.fromhex("02214c18"):
            raise RuntimeError("LZ4 output is not legacy format (expected 02 21 4c 18)")

        stock_args[stock_rec_arg] = str(lz4_recovery)
        candidate = temp / "vendor_boot.candidate.img"
        run([sys.executable, str(mkbootimg), *stock_args, "--vendor_boot", str(candidate)])
        payload_size = candidate.stat().st_size
        print(f"Rebuilt image payload: {payload_size} bytes")
        if payload_size > stock_size:
            raise RuntimeError(
                f"Rebuilt image ({payload_size}) exceeds stock image size ({stock_size}) "
                f"by {payload_size - stock_size} bytes; use --drop PATH to trim the recovery "
                "ramdisk. Refusing to truncate boot data."
            )
        with candidate.open("ab") as output:
            output.truncate(stock_size)

        verify_dir = temp / "verify"
        verify_args = unpack(candidate, verify_dir, unpacker)
        verify_rec = recovery_fragment(verify_args)
        verify_fragments = fragments_from_args(verify_args)
        if len(verify_fragments) != len(stock_fragments):
            raise RuntimeError("Vendor ramdisk fragment count changed")
        for original in keep:
            same = [item for item in verify_fragments
                    if item[0] == original[0] and item[1] == original[1]]
            if len(same) != 1 or digest(same[0][2]) != digest(original[2]):
                raise RuntimeError(
                    f"Stock fragment changed: type={original[0]}, name={original[1]!r}"
                )
        if magic(verify_rec[2]) != bytes.fromhex("02214c18"):
            raise RuntimeError("Final recovery fragment is not legacy LZ4")

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(candidate.read_bytes())
        print(f"SUCCESS: {args.output} = {args.output.stat().st_size} bytes (stock size)")
        print(f"Stock recovery fragment: {stock_rec_path.stat().st_size} bytes")
        print(f"New recovery fragment: {lz4_recovery.stat().st_size} bytes")
        print("All non-recovery stock fragments verified byte-for-byte.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
