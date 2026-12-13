# AERA Recovery Project for OnePlus 15

一加 15（`infiniti`）的 AERA Recovery 设备树，保留原 OrangeFox 设备树历史，并持续适配 AERA 原生功能。

| 项目 | 配置 |
| --- | --- |
| 机型 | OnePlus 15 |
| 设备代号 | `infiniti` |
| 平台 | Qualcomm SM8850（`canoe`） |
| 设备树分支 | `aera-16.0` |
| 恢复分区 | 独立 `recovery`，100 MiB |
| 界面默认值 | 简体中文、北京时间、24 小时制 |

## 功能支持

- 显示、触摸、文件管理及文件级加密数据访问。
- A/B 分区安装、备份与还原、ADB、MTP、ADB 旁载和 Fastbootd。
- Wi-Fi、振动、手电筒和充电状态。
- Adreno 840 图形与匹配的 gen80200 固件。
- 使用已安装原厂系统的 Qualcomm AGM/PAL 音频服务。
- KernelSU、KernelSU Next、SukiSU Ultra 集成，以及签名插件和在线更新。
- 原生 Adreno GPU 界面绘制与 120 Hz 显示；CPU 优先使用 `walt`，交互时短时提频，空闲后恢复原频率下限。

## 下载与更新

版本发布与更新记录见 [GitHub Releases](https://github.com/cvhhji/android_device_oneplus_infiniti-AERA/releases)。

已安装 AERA 时，可在“检查更新”选择稳定版或每夜版。安装器识别实际启动槽位，只更新该槽的 `recovery` 分区。

更新目录优先读取 [Gitee 镜像](https://gitee.com/zaomi/android_device_oneplus_infiniti-AERA)，读取失败后回退 GitHub Release。稳定版与每夜版独立维护。

## 插件

签名插件目录和固定摘要的插件包位于 `vendor/aera-plugins/`。插件管理器优先访问 Gitee，失败后使用 GitHub，下载后验证目录签名及完整包摘要。

## 上游与致谢

- [AERA Recovery Project](https://github.com/AERA-Recovery)
- [上游 infiniti 设备树](https://github.com/AERA-Recovery/android_device_oneplus_infiniti-AERA)
- 原 OrangeFox 设备树及相关开源项目贡献者。
