DEVICE_PATH := device/oneplus/infiniti



ALLOW_MISSING_DEPENDENCIES := true
BUILD_BROKEN_DUP_RULES := true
BUILD_BROKEN_ELF_PREBUILT_PRODUCT_COPY_FILES := true

BUILD_BROKEN_NINJA_USES_ENV_VARS += RTIC_MPGEN
BUILD_BROKEN_PLUGIN_VALIDATION := soong-libaosprecovery_defaults soong-libguitwrp_defaults soong-libminuitwrp_defaults soong-vold_defaults


TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := generic
TARGET_CPU_VARIANT_RUNTIME := oryon


ENABLE_CPUSETS := true
ENABLE_SCHEDBOOST := true


PRODUCT_PLATFORM := canoe
TARGET_BOOTLOADER_BOARD_NAME := $(PRODUCT_RELEASE_NAME)
TARGET_NO_BOOTLOADER := true


TARGET_BOARD_PLATFORM := sm8850
TARGET_BOARD_PLATFORM_GPU := qcom-adreno840
QCOM_BOARD_PLATFORMS += sm8850


TARGET_KERNEL_ARCH            := arm64
TARGET_KERNEL_HEADER_ARCH     := arm64
BOARD_KERNEL_IMAGE_NAME       := Image
BOARD_BOOT_HEADER_VERSION     := 4
BOARD_KERNEL_PAGESIZE         := 4096
TARGET_PREBUILT_KERNEL        := kernel/prebuilts/6.6/arm64/kernel-6.6
BOARD_MKBOOTIMG_ARGS          += --header_version $(BOARD_BOOT_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS          += --pagesize $(BOARD_KERNEL_PAGESIZE)

BOARD_RAMDISK_USE_LZ4 := true


AB_OTA_UPDATER := true
AB_OTA_PARTITIONS := \
    boot \
    init_boot \
    vendor_boot \
    dtbo \
    odm \
    product \
    system \
    system_ext \
    system_dlkm \
    vbmeta \
    vbmeta_system \
	vbmeta_vendor \
    vendor \
    vendor_dlkm


AB_OTA_PARTITIONS += \
    my_bigball \
    my_carrier \
    my_company \
    my_engineering \
    my_heytap \
    my_manifest \
    my_preload \
    my_product \
    my_region \
    my_stock \


BOARD_AVB_ENABLE := true


BOARD_PROPERTY_OVERRIDES_SPLIT_ENABLED := true
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 104857600


BOARD_SUPER_PARTITION_SIZE := 18907922432
BOARD_SUPER_PARTITION_GROUPS := qti_dynamic_partitions
BOARD_QTI_DYNAMIC_PARTITIONS_SIZE := 18903728128
BOARD_QTI_DYNAMIC_PARTITIONS_PARTITION_LIST := \
	system system_ext product vendor vendor_dlkm odm
BOARD_QTI_DYNAMIC_PARTITIONS_PARTITION_LIST += \
	my_bigball my_carrier my_company my_engineering my_heytap my_manifest my_preload my_product my_region my_stock

BOARD_PARTITION_LIST := $(call to-upper, $(BOARD_QTI_DYNAMIC_PARTITIONS_PARTITION_LIST))
$(foreach p, $(BOARD_PARTITION_LIST), $(eval BOARD_$(p)IMAGE_FILE_SYSTEM_TYPE := erofs))
$(foreach p, $(BOARD_PARTITION_LIST), $(eval TARGET_COPY_OUT_$(p) := $(call to-lower, $(p))))
BOARD_VENDOR_DLKMIMAGE_FILE_SYSTEM_TYPE := ext4


BOARD_USERDATAIMAGE_FILE_SYSTEM_TYPE := f2fs
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true


BOARD_USES_METADATA_PARTITION := true
BOARD_USES_QCOM_FBE_DECRYPTION := true
AERA_INCLUDE_CRYPTO := true
AERA_INCLUDE_CRYPTO_FBE := true
AERA_INCLUDE_FBE_METADATA_DECRYPT := true
AERA_USE_FSCRYPT_POLICY := 2


BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE := true
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
AERA_INCLUDE_FASTBOOTD := true
AERA_SKIP_ADDITIONAL_FSTAB := true
AERA_UI_ADAPTIVE_RESOLUTION := true


AERA_INCLUDE_LIBRESETPROP := true
AERA_INCLUDE_LPDUMP := true
AERA_INCLUDE_LPTOOLS := true
AERA_INCLUDE_REPACKTOOLS := true
AERA_INCLUDE_RESETPROP := true


AERA_ENABLE_ROOT_MANAGER := 1
AERA_ENABLE_MOBILE_DATA := 1
AERA_ENABLE_APP_MANAGER := 1
AERA_ROOT_MODULE_KERNELS := 6.12
AERA_ENABLE_EFISP := 1


TARGET_USES_LOGD := true
AERA_INCLUDE_LOGCAT := true
TARGET_RECOVERY_DEVICE_MODULES += debuggerd
TARGET_RECOVERY_DEVICE_MODULES += strace
TARGET_RECOVERY_DEVICE_MODULES += curl
RECOVERY_BINARY_SOURCE_FILES += $(TARGET_OUT_EXECUTABLES)/debuggerd
RECOVERY_BINARY_SOURCE_FILES += $(TARGET_OUT_EXECUTABLES)/strace
RECOVERY_BINARY_SOURCE_FILES += $(TARGET_OUT_EXECUTABLES)/curl


AERA_BRIGHTNESS_PATH := "/sys/class/backlight/panel0-backlight/brightness"
AERA_DEFAULT_BRIGHTNESS := 2047
AERA_FRAMERATE := 120
AERA_MAX_BRIGHTNESS := 4094
AERA_NO_SCREEN_BLANK := true
AERA_SCREEN_BLANK_ON_BOOT := true
AERA_THEME := portrait_hdpi
TARGET_USES_VULKAN := true


RECOVERY_SDCARD_ON_DATA := true
TARGET_USES_MKE2FS := true
AERA_ENABLE_FS_COMPRESSION := true
AERA_INCLUDE_FUSE_EXFAT := true
AERA_INCLUDE_FUSE_NTFS := true
AERA_INCLUDE_NTFS_3G := true
AERA_NO_EXFAT_FUSE := true


PLATFORM_VERSION := 99.87.36
PLATFORM_VERSION_LAST_STABLE := $(PLATFORM_VERSION)
PLATFORM_SECURITY_PATCH := 2099-12-31
VENDOR_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
BOOT_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
AERA_DEVICE_VERSION := OnePlus_15


AERA_SUPPORT_INPUT_AIDL_HAPTICS := true


TARGET_RECOVERY_QCOM_RTC_FIX := true
AERA_CUSTOM_CPU_TEMP_PATH := "/sys/class/thermal/thermal_zone45/temp"
AERA_EXCLUDE_APEX := true
AERA_EXCLUDE_DEFAULT_USB_INIT := true
AERA_DEFAULT_LANGUAGE := zh_CN
AERA_DEFAULT_TIMEZONE := TAIST-8
AERA_EXTRA_LANGUAGES := true
AERA_LOAD_VENDOR_MODULES := "oplus_bsp_synaptics_tcm2.ko oplus_bsp_tp_common.ko oplus_bsp_tp_custom.ko oplus_bsp_tp_focal_common.ko oplus_bsp_tp_ft3518.ko oplus_bsp_tp_ft3658u_spi.ko oplus_bsp_tp_ft3681.ko oplus_bsp_tp_ft3683g.ko oplus_bsp_tp_ft8057p.ko oplus_bsp_tp_goodix_comnon.ko oplus_bsp_tp_gt9916.ko oplus_bsp_tp_gt9966.ko oplus_bsp_tp_ilitek7807s.ko oplus_bsp_tp_ilitek_common.ko oplus_bsp_tp_notify.ko oplus_bsp_tp_novatek_common.ko oplus_bsp_tp_nt36528_noflash.ko oplus_bsp_tp_nt36532_noflash.ko oplus_bsp_tp_nt36672c_noflash.ko oplus_bsp_tp_syna_common.ko oplus_bsp_tp_tcm_S3908.ko oplus_bsp_tp_tcm_S3910.ko oplus_bsp_tp_td4377_noflash.ko q6_notifier_dlkm.ko spf_core_dlkm.ko audpkt_ion_dlkm.ko gpr_dlkm.ko audio_pkt_dlkm.ko q6_dlkm.ko adsp_loader_dlkm.ko audio_prm_dlkm.ko q6_pdr_dlkm.ko pinctrl_lpi_dlkm.ko swr_dlkm.ko swr_ctrl_dlkm.ko snd_event_dlkm.ko wcd_core_dlkm.ko mbhc_dlkm.ko sdca_registers_dlkm.ko wcd9xxx_dlkm.ko stub_dlkm.ko swr_dmic_dlkm.ko swr_haptics_dlkm.ko hdmi_dlkm.ko lpass_cdc_wsa2_macro_dlkm.ko lpass_cdc_wsa_macro_dlkm.ko lpass_cdc_va_macro_dlkm.ko lpass_cdc_rx_macro_dlkm.ko lpass_cdc_tx_macro_dlkm.ko lpass_cdc_dlkm.ko wsa884x_dlkm.ko wsa883x_dlkm.ko wcd938x_dlkm.ko wcd938x_slave_dlkm.ko wcd939x_dlkm.ko wcd939x_slave_dlkm.ko wcd9378_dlkm.ko wcd9378_slave_dlkm.ko lpass_bt_swr_dlkm.ko machine_dlkm.ko oplus_audio_extend.ko oplus_audio_tfa98xx_v6.ko oplus_audio_daemon.ko oplus_audio_netlink.ko frpc-adsprpc.ko oplus_chg_v2.ko stm_st54se_gpio.ko nxp-nci.ko msm_kgsl.ko"



AERA_POST_DECRYPT_MODULES := "smem-mailbox.ko cnss_prealloc.ko cnss_utils.ko cnss_plat_ipc_qmi_svc.ko cnss_nl.ko wlan_firmware_service.ko cnss2.ko rfkill.ko btpower.ko btfmcodec.ko bt_fm_swr.ko cfg80211.ko gsim.ko rmnet_mem.ko ipam.ko qca_cld3_peach_v2.ko"

AERA_SUPPORT_FINGERPRINT := 1

ifeq ($(AERA_SUPPORT_FINGERPRINT),1)
AERA_POST_DECRYPT_MODULES := "$(subst ",,$(AERA_POST_DECRYPT_MODULES)) panel_event_notifier.ko oplus_bsp_uff_fp_driver.ko"
endif

AERA_LOAD_VENDOR_MODULES_EXCLUDE_GKI := true
AERA_USE_SERIALNO_PROPERTY_FOR_DEVICE_ID := true
AERA_USE_TOOLBOX := true
AERA_INPUT_BLACKLIST := "hbtp_vm"

ifneq ($(AERA_SUPPORT_FINGERPRINT),1)
BOARD_RECOVERY_IMAGE_PREPARE += rm -rf \
    $(TARGET_RECOVERY_ROOT_OUT)/system/bin/aera-fingerprint \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/aera-fingerprint \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/bin/aera-fingerprint \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/bin/hw/vendor.oplus.hardware.biometrics.fingerprint@2.1-service_uff \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/bin/hw/aera-fingerprint-service \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/bin/aera-fingerprint-prepare \
    $(TARGET_RECOVERY_ROOT_OUT)/init.recovery.fingerprint.rc \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/etc/init/init.recovery.aera-fingerprint.rc \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/etc/vintf/manifest/aera.fingerprint.xml \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.frameworks.sensorservice-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.hardware.common.fmq-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.hardware.sensors-V3-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/liboplus-uah-client.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/libosenseaidlhalclient.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/libosensenativeproxy_client.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/libsensorndkbridge.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/libshims_aidl_fingerprint_v3.oplus.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/libtinyxml2-v36.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/vendor.oplus.hardware.olc2-V3-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/vendor.oplus.hardware.osense.client-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/vendor.oplus.hardware.performance-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/vendor.oplus.hardware.touch-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/vendor.oplus.hardware.urcc-V1-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.hardware.biometrics.fingerprint-V3-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.hardware.biometrics.common-V3-ndk.so \
    $(TARGET_RECOVERY_ROOT_OUT)/vendor/lib64/android.hardware.keymaster-V4-ndk.so
endif

AERA_INCLUDE_OMAPI := true

AERA_USE_EXTREME_COMPRESSION := 1

AERA_COPY_RUNTIME_TO_RAM := 1
