LOCAL_PATH := $(call my-dir)

ifeq ($(TARGET_DEVICE),infiniti)
include $(call all-subdir-makefiles,$(LOCAL_PATH))
endif
