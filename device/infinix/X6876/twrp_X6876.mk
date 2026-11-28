# Infinix GT 30 5G (X6876, MT6878) - OrangeFox/TWRP product makefile
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)

# TODO: verify this path in your OrangeFox sync (run: ls vendor/). Some syncs use vendor/twrp, others vendor/recovery.
$(call inherit-product, vendor/twrp/config/common.mk)

$(call inherit-product, $(LOCAL_PATH)/device.mk)

PRODUCT_DEVICE := X6876
PRODUCT_NAME := twrp_X6876
PRODUCT_BRAND := Infinix
PRODUCT_MODEL := Infinix X6876
PRODUCT_MANUFACTURER := INFINIX
