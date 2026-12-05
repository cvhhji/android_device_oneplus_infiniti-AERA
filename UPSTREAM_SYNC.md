# infiniti 上游同步记录

核对日期：2026-12-05。设备树上游为 AERA-Recovery/android_device_oneplus_infiniti-AERA，审查范围为 351efa7 之后至 f7fca594b38ed8f09ade2b655b1798a417c21858。

本次移植八个提交：23ffb2e、4f01d64、96ae5ac、02c0170、f51dde1、4a36f2b、3974f33、f7fca59，涵盖 sideload 的 ADB 服务控制、音频挂载隔离、充电 HAL 选择、6.12 Root 模块筛选、EFISP、指纹认证、运行包压缩和硬件依赖 RAM 快照。

AERA recovery 核心锁定 1cabc50919d2587ba986f679f946f52963130fc1，vendor/recovery 锁定 0a060cf8c9d07961f3c468adb913b2997e7a390a。浏览器字体与单次会话恢复补丁已适配新的持久会话流程。原有中文、时间、网络、运营商名称、NR 确认和单槽安装策略继续保留。

新核心按配置显式启用功能，设备树开启 Root 管理、蜂窝数据和应用管理，并在产品配置中直接包含原生蜂窝辅助进程，避免产品解析早于 BoardConfig 时遗漏。

验证包括各源补丁在精确 revision 上的应用检查、Python/Shell/YAML/XML 语法及差异检查。此记录不表示新版本已经在 infiniti 上安装或完成实机验收；现有第 39 轮镜像、发布标签和已确认的实测记录保持原样。
