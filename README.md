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
- 120 Hz 显示、原生 GPU 绘制及显示栅栏提交；交互时大核短时提升到 3.8592 GHz、GPU 到 826 MHz，停手后恢复。
- 使用已安装原厂系统的 Qualcomm AGM/PAL 音频服务。
- KernelSU、KernelSU Next、SukiSU Ultra 集成，以及签名插件和在线更新。

图形、音频等设备依赖来自匹配的一加 15 原厂系统。功能支持范围以对应版本的发布说明和实机验收结果为准。

显示栅栏与短时频率策略已通过临时组件实测，连续拖动多数约 100–116 fps，仍有少量较低帧率窗口。频率从本机原始表中匹配，保留温控与异常恢复；完整镜像冷启动仍需单独验收。

## 下载与更新

从 [GitHub Releases](https://github.com/cvhhji/android_device_oneplus_infiniti-AERA/releases) 下载版本对应的镜像、签名安装 ZIP 和 `SHA256SUMS`。

已安装 AERA 时，可在“检查更新”选择稳定版或每夜版。安装器识别实际启动槽位，只更新该槽的 `recovery` 分区。此设备使用独立恢复分区，安装包不能与一加 16 的 `vendor_boot` 包混用。

更新目录优先使用 [Gitee 镜像](https://gitee.com/zaomi/android_device_oneplus_infiniti-AERA)，GitHub Release 提供备用下载。设备收到更新取决于对应通道是否已上传该版本；Actions 构建成功后仍需核验和发布产物。

## 构建与产物

使用本仓库 [GitHub Actions](https://github.com/cvhhji/android_device_oneplus_infiniti-AERA/actions/workflows/build-aera.yml) 的 **Build AERA Recovery infiniti** 工作流。推送 `aera-16.0` 的有效构建变更，或手动运行工作流，即可同步固定版本的 AERA 源码并编译。

上游构建平台为 Android 16 的 `aera-16.0`；产物中的 `17.0` 是本仓库的版本命名。主要交付文件为：

- `AERA-infiniti-aera-17.0-recovery.img`
- `AERA-infiniti-aera-17.0-recovery.zip`
- `SHA256SUMS`、`SOURCE_COMMIT`、精确依赖清单和稳定／每夜更新目录。

## 插件与镜像

签名插件目录和固定摘要的插件包位于 `vendor/aera-plugins/`。插件管理器优先访问 Gitee，失败后使用 GitHub，下载后验证目录签名及完整包摘要。大文件镜像采用分片下载并自动重组。

Gitee 镜像通过本机直接 Git 上传维护。源码推送、Actions 成功和镜像上传是独立步骤，不代表已同步发布。

## 上游与致谢

- [AERA Recovery Project](https://github.com/AERA-Recovery)
- [上游 infiniti 设备树](https://github.com/AERA-Recovery/android_device_oneplus_infiniti-AERA)
- 原 OrangeFox 设备树及相关开源项目贡献者。

本 README 参考上游的设备信息、硬件支持和构建结构，并补充本仓库的交付与更新方式。
