$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)


$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)


$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/compression.mk)


$(call inherit-product, $(SRC_TARGET_DIR)/product/emulated_storage.mk)


$(call inherit-product, vendor/twrp/config/common.mk)


$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)



$(call inherit-product, device/oneplus/infiniti/device.mk)

PRODUCT_DEVICE := infiniti
PRODUCT_NAME := twrp_infiniti
PRODUCT_BRAND := oneplus
PRODUCT_MODEL := OnePlus 15
PRODUCT_MANUFACTURER := oneplus

PRODUCT_GMS_CLIENTID_BASE := android-oplus

PRODUCT_BUILD_PROP_OVERRIDES += \
    PRIVATE_BUILD_DESC="canoe-user 16 BP2A.250605.015 1760974259136 release-keys"

BUILD_FINGERPRINT := oplus/ossi/ossi:16/BP2A.250605.015/1760974259136:user/release-keys


AERA_STATUS_ICONS_ALIGN := center
