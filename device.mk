LOCAL_PATH := device/oneplus/infiniti


BOARD_SHIPPING_API_LEVEL := 34
PRODUCT_SHIPPING_API_LEVEL := 34
PRODUCT_TARGET_VNDK_VERSION := 34


PRODUCT_USE_DYNAMIC_PARTITIONS := true

ifeq ($(AERA_ENABLE_MOBILE_DATA),1)
PRODUCT_PACKAGES += aera-cellular-provider
endif

PRODUCT_PACKAGES += \
    aera-audio-bridge \
    aera-audio-service \
    aera-browser-jail \
    aera-gpu-probe \
    aera-infiniti-wlan-mac \
    curl \
    lpflash \
    lpmake \
    lpunpack \
    aera_thermal_guard




PRODUCT_VENDOR_PROPERTIES += \
    ro.hardware.egl=adreno


PRODUCT_EXTRA_RECOVERY_KEYS += \
	$(LOCAL_PATH)/security/local_OTA \
	$(LOCAL_PATH)/security/special_OTA


PRODUCT_SOONG_NAMESPACES += $(LOCAL_PATH)


PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/network/cacert.pem:recovery/root/system/etc/security/aera-cacert.pem


$(call inherit-product, $(LOCAL_PATH)/aera_infiniti.mk)
