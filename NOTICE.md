# 来源与许可证范围

Copyright 2026 HelloClyde. 本项目独立于原设备厂商。

除下列 Debug 移植文件外，本仓库新增构建、测试、封装和补丁源码使用根目录 Apache-2.0 LICENSE。该许可仅覆盖有权许可的自有材料。

- `firmware-600/vendor/9288-debug/`、`firmware-600/src/debug/`、`firmware-600/tests/debug_models/`、派生的 `firmware-600/tests/test_file*.py` / `test_host*.py`、`debugger/` 以及派生的 `tools/debug_client_licenses.py`：参考 HelloClyde/BBK9288-debug，固定提交 `d8a1ee4cf8c1dde65b85481bd3deedb22cdb7f78`，GPL-3.0-only。保留该项目的完整 LICENSE、来源及原文件哈希。修改包括 9288S 地址/时钟绑定、保留键盘定时器、后台任务与系统菜单整合、不同服务身份和客户端界面。此声明不把原厂二进制重新许可为 GPL，也不宣称其公开发行授权已经成立。
- 电脑客户端包含 CPython、Tcl/Tk、Pillow、pyserial；PyInstaller 是构建依赖。随 ZIP 和 EXE 保留实际版本及第三方许可清单。

- BBK/SEIKO EPSON 原版固件与 SDK 的原始版权归其权利人。SDK 头文件中存在允许复制、修改、分发且要求保留声明的 EPSON 授权，逐文件保留原文；不能把该授权扩展为整个原厂包的统一许可。
- 原版 Apmk 打包器、未附明确许可的原始例程/头文件，以及原始/衍生固件，不宣称采用 Apache-2.0。其中未附明确分发许可的材料，不能从本仓库的公开可见性推导出新增版权授权；原始权利和逐项许可范围继续适用。
- SDK 的 `include/9288s_sdk.h`、`runtime/9288s_crt.c`、D300 校验及装载布局参考来自 HelloClyde/BBK9288S-600-BBasic，提交 `85390b4e0e1336f876f292a3045b21d08440b732`，Apache-2.0。保留此来源与仓库 LICENSE。
- LLVM 来自 autch/llvm-s1c33 固定提交，native ABI 修改见 patch。LLVM 的许可证与例外见 `toolchain/LLVM-LICENSE.TXT`；工具链 ZIP 中另保留该文件。Windows VC runtime DLL 作为现有本地工具链运行依赖随构建依赖包保留，属于 Microsoft 原权利范围，不被本项目许可证重新许可。
- QEMU 与其依赖采用各自许可证。保留 GPL COPYING/LGPL COPYING.LIB，确切二进制、上游源码地址和源代码提交见 `toolchain/QEMU-PROVENANCE.json`。QEMU 依赖 DLL 来自该本地包，上游 glib、libiconv、gettext、PCRE2、pixman、winpthreads、zlib 各自许可继续适用；尚未声称此包完成对公众重新发行所需的完整第三方许可审计。
- 不包含 NAND、用户存档、字库、原机应用集合、私钥或账号凭据。固定二进制下载不等于从外部工具链源码逐字节可复现。

`firmware-600/research/TSW600_LOADER_SIGNATURE.json` 含用户只读采集的原厂引导代码片段，用于有限版本匹配；这些第三方二进制片段不被自有代码的 Apache-2.0 重新许可，原始权利继续归相应权利人。
