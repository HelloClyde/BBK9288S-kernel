# 来源与许可证范围

Copyright 2026 HelloClyde. 本项目独立于原设备厂商。

根目录 Apache-2.0 LICENSE 适用于有权许可的自有构建、测试和整理工具。它不为原厂固件及其恢复表达、原版 SDK、字体、词库或第三方资料另行授予版权许可。不能将本仓库的可见性理解为这些材料已经获得统一开源授权。

- 原厂固件及 SDK 的原始权利归 BBK、SEIKO EPSON 等相应权利人。复原源码保留原厂地址、ABI 及行为的来源说明；原有第三方声明继续适用，许可未明确的部分不宣称采用 Apache-2.0。
- 测试夹具中引用的 Epson SDK 头文件保留各文件的原始版权和再分发条件。需要真实 SDK 的测试使用外部固定版本 `Down_Include`，不得把单个头文件的授权扩展为整个 SDK 的统一许可。
- `firmware-rebuild/tests/fixtures/launcher-flow/app.bin` 是 56 字节的自有合成测试程序，旁边保留 `app.c` 和 `app.ld`；测试会实际重编并逐字节核对，不是原厂应用转储。
- LLVM S1C33 工具链和 QEMU 为外部依赖，分别遵守其上游许可。本分支不分发其可执行文件、DLL 或 SDK 包。确切依赖身份及已知来源限制见 `dependencies.lock.json` 和 `docs/BUILDING.md`。
- 本分支不包含升级分支的 GPL USB Debug 实现，也不包含原厂镜像、NAND、用户存档、PEN／字体载荷、私钥或账号凭据。

历史恢复文档中的本机证据路径仅用于说明当时的实验出处，不代表这些外部材料已经收录或获准再分发。
