# Source copyright and license notices

The notices below were retained from the source files when code comments were removed. Existing standalone license files continue to apply.

## Android.bp

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

## Android.mk

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

## AndroidProducts.mk

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

Copyright (C) 2024 The OrangeFox Recovery Project

SPDX-License-Identifier: GPL-3.0-or-later

## BoardConfig.mk

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

Copyright (C) 2024-2025 The OrangeFox Recovery Project

SPDX-License-Identifier: GPL-3.0-or-later

## aera_infiniti.mk

Copyright (C) 2025 The OrangeFox Recovery Project

## audio/Android.bp

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0

## audio/aera_agm_service.c

Copyright (C) 2026 AERA Recovery Project contributors
SPDX-License-Identifier: Apache-2.0
Small recovery-side host for Qualcomm's device-matched AGM implementation.
The proprietary implementation is supplied by the installed-runtime view,
either partition-backed or copied to RAM. Plugins never receive /dev/snd
or partition access.

## audio/aera_audio_bridge.cpp

Copyright (C) 2026 AERA Recovery Project contributors
SPDX-License-Identifier: Apache-2.0
Narrow plugin-to-AGM PCM bridge for Infiniti / OnePlus 15 recovery. Untrusted
plugins never receive access to ALSA, Binder, stock partitions, or this
process. Only the dedicated browser and media UIDs may connect and send
fixed-format audio over one abstract local socket.

## device.mk

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

Copyright (C) 2024 The OrangeFox Recovery Project

SPDX-License-Identifier: GPL-3.0-or-later

## gpu/egl_probe.cpp

Copyright (C) 2026 AERA Recovery Project contributors
SPDX-License-Identifier: Apache-2.0

## mobile_data/daemon.cpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/modem_features.hpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/operator_name.hpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/qmi.hpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/readonly-guard.c

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/registration.hpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/sharedmem-uio.c

SPDX-License-Identifier: BSD-3-Clause */

## mobile_data/sim.hpp

SPDX-License-Identifier: Apache-2.0 */

## mobile_data/translate-safe.c

SPDX-License-Identifier: Apache-2.0 */

## recovery/root/init.recovery.qcom.rc

Copyright (c) 2017-2018,2020-2021 The Linux Foundation. All rights reserved.

* Redistributions of source code must retain the above copyright

* Redistributions in binary form must reproduce the above copyright

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"

NON-INFRINGEMENT ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR

## recovery/root/init.recovery.usb.rc

Copyright (c) 2011-2023, The Linux Foundation. All rights reserved.

* Redistributions of source code must retain the above copyright

* Redistributions in binary form must reproduce the above copyright

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"

NON-INFRINGEMENT ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR

## recovery/root/system/bin/aera-audio-bootstrap

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0

## recovery/root/system/etc/recovery.fstab

Copyright (c) 2019-2020 The Linux Foundation. All rights reserved.

* Redistributions of source code must retain the above copyright

* Redistributions in binary form must reproduce the above

copyright notice, this list of conditions and the following

GRANTED BY THIS LICENSE. THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR

## recovery/root/vendor/bin/aera-audio-bootstrap-ram

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0

## recovery/root/vendor/bin/aera-fingerprint-prepare

SPDX-License-Identifier: Apache-2.0

## recovery/root/vendor/bin/aera-runtime-firmware

SPDX-License-Identifier: Apache-2.0

## recovery/root/vendor/bin/init.kernel.post_boot-canoe_default_6_2.sh

Copyright (c) Qualcomm Technologies, Inc. and/or its subsidiaries.

Copyright (c) 2009-2012, 2014-2019, The Linux Foundation. All rights reserved.

* Redistributions of source code must retain the above copyright

* Redistributions in binary form must reproduce the above copyright

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"

NON-INFRINGEMENT ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR

## recovery/root/vendor/etc/card-defs.xml

Copyright (c) 2019, 2021, The Linux Foundation. All rights reserved.
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:
    * Redistributions of source code must retain the above copyright
      notice, this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above
      copyright notice, this list of conditions and the following
      disclaimer in the documentation and/or other materials provided
      with the distribution.
    * Neither the name of The Linux Foundation nor the names of its
      contributors may be used to endorse or promote products derived
      from this software without specific prior written permission.
THIS SOFTWARE IS PROVIDED "AS IS" AND ANY EXPRESS OR IMPLIED
WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT
ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS
BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR
BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE
OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN
IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
Changes from Qualcomm Innovation Center are provided under the following license:
Copyright (c) 2022-2024 Qualcomm Innovation Center, Inc. All rights reserved.
SPDX-License-Identifier: BSD-3-Clause-Clear
-->

## recovery/root/vendor/etc/gpfspath_oem_config.xml

Copyright (c) 2017 Qualcomm Technologies, Inc.
All Rights Reserved.
Confidential and Proprietary - Qualcomm Technologies, Inc.

## recovery/root/vendor/etc/init/android.hardware.boot-service.qti.rc

Copyright (c) 2023 Qualcomm Innovation Center, Inc. All rights reserved.

SPDX-License-Identifier: BSD-3-Clause-Clear

## recovery/root/vendor/etc/init/android.hardware.security.onekeymint-service-qti.rc

Copyright (c) 2021 Qualcomm Technologies, Inc.

## recovery/root/vendor/etc/init/qseecomd.rc

Copyright (c) 2019 Qualcomm Technologies, Inc.

## recovery/root/vendor/etc/init/ssgtzd.rc

Copyright (c) 2019 Qualcomm Technologies, Inc.

## recovery/root/vendor/etc/mem_logger_config.xml

Config file for mem logger
    Copyright (c) 2023-2024 Qualcomm Innovation Center, Inc. All rights reserved.
    SPDX-License-Identifier: BSD-3-Clause-Clear -->

## recovery/root/vendor/etc/ueventd.rc

Copyright (c) 2012-2015, 2017-2021, The Linux Foundation. All rights reserved.

* Redistributions of source code must retain the above copyright

* Redistributions in binary form must reproduce the above copyright

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"

NON-INFRINGEMENT ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR

Copyright (c) 2022-2024 Qualcomm Innovation Center, Inc. All rights reserved.

* Redistributions in binary form must reproduce the above

copyright notice, this list of conditions and the following

GRANTED BY THIS LICENSE. THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR

## recovery/root/vendor/etc/vintf/manifest/aera.audio.agm.xml

Copyright (C) 2026 AERA Recovery Project contributors -->

## recovery/root/vendor/etc/vintf/manifest/vendor.oplus.hardware.charger.xml

Copyright (C) 2026 AERA Recovery Project contributors -->

## recovery/root/vendor/etc/wifi/vendor_cmd.xml

Copyright (c) 2020, The Linux Foundation. All rights reserved.
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:
    * Redistributions of source code must retain the above copyright
      notice, this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above
      copyright notice, this list of conditions and the following
      disclaimer in the documentation and/or other materials provided
      with the distribution.
    * Neither the name of The Linux Foundation nor the names of its
      contributors may be used to endorse or promote products derived
      from this software without specific prior written permission.
THIS SOFTWARE IS PROVIDED "AS IS" AND ANY EXPRESS OR IMPLIED
WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT
ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS
BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR
BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE
OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN
IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
Changes from Qualcomm Innovation Center are provided under the following license:
Copyright (c) 2021-2022 Qualcomm Innovation Center, Inc. All rights reserved.
SPDX-License-Identifier: BSD-3-Clause-Clear

## thermalguard/ThermalGuard.cpp

Copyright (C) 2026 The OrangeFox Recovery Project
SPDX-License-Identifier: GPL-3.0-or-later

## tools/aera_https_download.hpp

SPDX-License-Identifier: Apache-2.0

## tools/aera_network_fallback.hpp

SPDX-License-Identifier: Apache-2.0

## twrp_infiniti.mk

Copyright (C) 2025 The Android Open Source Project

Copyright (C) 2025 SebaUbuntu's TWRP device tree generator

SPDX-License-Identifier: Apache-2.0

Copyright (C) 2024 The OrangeFox Recovery Project

SPDX-License-Identifier: GPL-3.0-or-later

## vendorsetup.sh

Copyright (C) 2020-2025 The OrangeFox Recovery Project

## wifi/Android.bp

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0

## wifi/aera_wlan_mac.c

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0

## wifi/qrtr/lib/qmi.c

Copyright (c) 2017, The Linux Foundation. All rights reserved.
Copyright (C) 2017-2018 Linaro Ltd.
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:
* Redistributions of source code must retain the above copyright
  notice, this list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above
  copyright notice, this list of conditions and the following
  disclaimer in the documentation and/or other materials provided
  with the distribution.
* Neither the name of The Linux Foundation nor the names of its
  contributors may be used to endorse or promote products derived
  from this software without specific prior written permission.
THIS SOFTWARE IS PROVIDED "AS IS" AND ANY EXPRESS OR IMPLIED
WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT
ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS
BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR
BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE
OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN
IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

## wifi/tests/mac_test.c

Copyright (C) 2026 AERA Recovery Project contributors

SPDX-License-Identifier: Apache-2.0
