# stock/ - original firmware images for the X6876

The OrangeFox workflow reads the ORIGINAL stock images from this folder.

Required:
- `vendor_boot.img`  stock vendor_boot, unmodified. Its platform ramdisk, dtb, bootconfig and
  header args are kept; only the `recovery` fragment is replaced.

Optional (reference / future prebuilt kernel + dtb work):
- `boot.img`, `init_boot.img`, `vbmeta.img`, `dtbo.img`

Files over 100 MB need Git LFS (`git lfs track "stock/*.img"`); the workflow checks out LFS files.
Pull them from the same firmware build that is installed on the phone.
