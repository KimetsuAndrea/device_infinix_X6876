DEVICE_PATH := device/infinix/X6876

# Architecture (64-bit only: abilist32 is empty)
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := generic

# Platform
TARGET_BOARD_PLATFORM := mt6878
TARGET_BOOTLOADER_BOARD_NAME := Infinix-X6876
TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true

# A/B + virtual A/B + dynamic partitions
AB_OTA_UPDATER := true
AB_OTA_PARTITIONS += boot init_boot vendor_boot vbmeta vbmeta_system vbmeta_vendor \
    system system_ext vendor product odm
BOARD_SUPER_PARTITION_SIZE := 12784238592
BOARD_SUPER_PARTITION_GROUPS := main
BOARD_MAIN_SIZE := 12782141440
BOARD_MAIN_PARTITION_LIST := system system_ext vendor product odm vendor_dlkm odm_dlkm system_dlkm

# Kernel stays in the stock boot partition. A placeholder satisfies OrangeFox's kernel step.
BOARD_KERNEL_IMAGE_NAME := Image
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/kernel_empty
BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE := true

# Boot image: recovery lives in vendor_boot (no recovery partition). Values from stock vendor_boot_a unpack.
BOARD_BOOT_HEADER_VERSION := 4
BOARD_KERNEL_PAGESIZE := 4096
BOARD_KERNEL_BASE := 0x00000000
BOARD_KERNEL_OFFSET := 0x40000000
BOARD_RAMDISK_OFFSET := 0x66f00000
BOARD_TAGS_OFFSET := 0x47c80000
BOARD_DTB_OFFSET := 0x47c80000
BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2
BOARD_RAMDISK_USE_LZ4 := true
BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := true
BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT := true
# BOARD_INCLUDE_DTB_IN_BOOTIMG := true
# TODO: stock vendor_boot dtb (~328 KB) goes in prebuilt/dtb; exact variable name depends on the tree base.
BOARD_MKBOOTIMG_ARGS += --header_version $(BOARD_BOOT_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS += --ramdisk_offset $(BOARD_RAMDISK_OFFSET)
BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_TAGS_OFFSET)
BOARD_MKBOOTIMG_ARGS += --dtb_offset $(BOARD_DTB_OFFSET)

# Kernel stays in the stock boot partition. A prebuilt one is only needed if the build demands it:
# TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/kernel   # kernel from stock boot_a.img

# Filesystems / fstab
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
BOARD_HAS_LARGE_FILESYSTEM := true
BOARD_USES_METADATA_PARTITION := true
RECOVERY_SDCARD_ON_DATA := true
TARGET_USES_MKE2FS := true

# Crypto (FBE v2 + metadata encryption, inline crypt)
TW_INCLUDE_CRYPTO := true
TW_INCLUDE_CRYPTO_FBE := true
TW_INCLUDE_FBE_METADATA_DECRYPT := true
# TODO: confirm patch-level handling for keymint on Android 16 (TWRP/OrangeFox read these from /system at runtime on many trees)
PLATFORM_VERSION := 16.1.0
# PLATFORM_VERSION_LAST_STABLE := $(PLATFORM_VERSION)
PLATFORM_SECURITY_PATCH := 2127-12-31
VENDOR_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
BOOT_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)

# Display: panel name in stock modules is ..._fhdp1224x2720_..._x6876, so 1224x2720 (confirm with: wm size)
TARGET_SCREEN_WIDTH := 1224
TARGET_SCREEN_HEIGHT := 2720
TW_THEME := portrait_hdpi
TW_BRIGHTNESS_PATH := /sys/class/leds/lcd-backlight/brightness
TW_MAX_BRIGHTNESS := 5119
TW_DEFAULT_BRIGHTNESS := 1500

# Misc
TW_USE_TOOLBOX := true
TW_EXCLUDE_DEFAULT_USB_INIT := true
TW_EXTRA_LANGUAGES := true
TW_INCLUDE_NTFS_3G := true
