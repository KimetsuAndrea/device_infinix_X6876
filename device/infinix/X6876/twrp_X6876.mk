# Infinix GT 30 5G (X6876, MT6878) - OrangeFox product makefile
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/compression.mk)
$(call inherit-product, $(LOCAL_PATH)/device.mk)
$(call inherit-product-if-exists, vendor/twrp/config/common.mk)

PRODUCT_DEVICE := X6876
PRODUCT_NAME := twrp_X6876
PRODUCT_BRAND := Infinix
PRODUCT_MODEL := Infinix X6876
PRODUCT_MANUFACTURER := INFINIX