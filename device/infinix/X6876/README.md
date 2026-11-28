# device/infinix/X6876 - first draft (untested)

Infinix GT 30 5G, MT6878, Android 16, virtual A/B, recovery in vendor_boot (header v4).

Values taken from the real device: vendor_boot header/offsets, super size and group, fstab encryption flags,
backlight path and max (5119), touch modules (tui-common, gt9895, gt9896s).

Still TODO (search for "TODO"):
 - keymint/gatekeeper/weaver/boot HAL packages for decryption (device.mk)
 - stock dtb into prebuilt/, prebuilt kernel only if the build demands it
 - vendor/ path used in twrp_X6876.mk, OrangeFox flag names in vendorsetup.sh
 - verify screen size and patch-level settings

Stock vendor_ramdisk00 (platform fragment) already loads display, UFS, USB and key modules.
Plan: build this, extract the "recovery" fragment from the built vendor_boot.img, and repack it with the
stock vendor_ramdisk00, dtb and empty bootconfig (see mkbootimg command from the conversation).
Test on slot B only. Keep stock vendor_boot/boot/vbmeta backups.
