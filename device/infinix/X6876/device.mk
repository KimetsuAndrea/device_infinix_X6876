LOCAL_PATH := $(call my-dir)

PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_VIRTUAL_AB_OTA := true
PRODUCT_FULL_TREBLE_OVERRIDE := true

# Decryption services found on the stock vendor partition (/vendor/bin/hw):
#   android.hardware.boot-service.mtk
#   android.hardware.gatekeeper-service.trustonic
#   android.hardware.security.keymint@3.0-service.trustonic
# These are prebuilt vendor binaries, not modules in the OrangeFox tree, so they must NOT go in
# PRODUCT_PACKAGES. Copy the binaries, their .rc files and their libraries from the phone into
# recovery/root/ instead (next step), then list them with PRODUCT_COPY_FILES if needed.
