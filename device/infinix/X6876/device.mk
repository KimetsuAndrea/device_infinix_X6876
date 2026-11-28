LOCAL_PATH := $(call my-dir)

PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_VIRTUAL_AB_OTA := true

# TODO (decryption): boot control + keymint/gatekeeper/weaver HALs from /vendor.
# Find the real service names first:
#   ls /vendor/bin/hw | grep -Ei "keymint|keymaster|gatekeeper|weaver|boot"
# then add the matching PRODUCT_PACKAGES and copy the binaries/libs into recovery/root.

android.hardware.boot-service.mtk
android.hardware.gatekeeper-service.trustonic
android.hardware.security.keymint@3.0-service.trustonic