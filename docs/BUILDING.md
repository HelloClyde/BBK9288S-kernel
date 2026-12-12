# 构建原厂复原快照

以下命令从仓库根目录运行。Python 3.11+；涉及截图的历史工具还需要 Pillow。S1C33 编译器不是普通 ARM／x86 Clang，必须具有本项目验证过的 native ABI。依赖身份见根目录 `dependencies.lock.json`；不自动下载原厂输入。

## 输入与外部工具

`BBK9288S_SOURCE` 指向 2,523,332 字节的原厂 KNL，SHA-256 必须为 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。构建器会校验格式、长度、校验和及固定输入哈希。KNL 的前 64 字节是头部，机体基址为 `0x02000000`。

`BBK9288S_TOOLCHAIN` 指向包含 `bin/clang.exe`、`bin/ld.lld.exe`、`bin/llvm-objcopy.exe` 和 `bin/llvm-readelf.exe` 的工具链根目录。当前实际 Clang 为 **22.1.1**；旧工具包目录中的版本标签不能作为编译器身份。`BBK9288S_QEMU` 指向提供 `bbk9288s` 机器的 `qemu-system-s1c33.exe`。

```powershell
$env:BBK9288S_SOURCE = 'D:\inputs\9288s-kernel.bin'
$env:BBK9288S_TOOLCHAIN = 'D:\tools\s1c33-native'
$env:BBK9288S_QEMU = 'D:\tools\qemu\qemu-system-s1c33.exe'
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python firmware-rebuild/tools/build_system_c.py
```

首次构建会使用停止状态的 QEMU 解码全部 65,536 种 16 位编码，并通过实际汇编器资格检查。未知或不能保持编码的项明确保留，不假称已经恢复。缓存放在被 Git 忽略的 `firmware-rebuild/build/` 中。

主要输出：`build/baseline/kernel-9288s-native-rebuilt.bin` 为原厂固定布局重建；`build/system-linked/kernel-system-C.bin` 为部分 C 统一链接候选。各步 JSON 报告记录固定输入、实际工具、类型、回调及重定位结果。原厂未恢复区仍保留，不能用于声称完整源码重编或任意整体搬移。

## 检查

```powershell
python firmware-rebuild/tools/audit_typed_API_adapters.py
python firmware-rebuild/tools/audit_c_stack.py
python -m unittest discover -s firmware-rebuild/tests -p test_rsp_transport.py -v
python -m unittest discover -s firmware-rebuild/tests -p test_remote_packet_protocol.py -v
python -m unittest discover -s firmware-rebuild/tests -p test_timeout_observer.py -v
```

最初 C1526 工具拆分验证了 12 个相关主机测试模块，共 82 项；C1571 最终发布树直接复查运行 74 项，其中 4 项因未生成完整构建产物而跳过。完整模块名单及实际命令见 `docs/PUBLICATION_VALIDATION.json`。历史全量诊断命令为 `python -m unittest discover -s firmware-rebuild/tests -v`。该全集包含依赖旧批次生成工件及旧回调数量的检查，当前未全过，不能把它当成本快照已通过的发布门；具体失败计数保留在验证记录中。

ABI 验证工具还需要外部真实 SDK 头文件：将 `BBK9288S_SDK_INCLUDE` 设为固定 SDK 提交中的 `vendor/Down_Include`。清单中的逐文件 SHA-256 才是实际输入约束。以本批为例，在完成默认 `system-linked` 构建后运行：

```powershell
$env:BBK9288S_SDK_INCLUDE = 'D:\sdk\vendor\Down_Include'
python firmware-rebuild/tools/verify_caret_dialog_sdk.py
python firmware-rebuild/tools/verify_audio_control_sdk.py
python firmware-rebuild/tools/verify_calibration_pixels_sdk.py
python firmware-rebuild/tools/verify_font_reload_sdk.py
python firmware-rebuild/tools/test_stock_usb_application_actual.py --build system-linked --out stock-USB-check
python firmware-rebuild/tools/test_caret_dialog_actual.py --build system-linked --out caret-dialog-check
```

部分验证工具要求输出目录尚不存在。重复验证时指定新的输出目录，保留先前失败报告。需要 NAND 或 PEN／字库的测试另行提供合法持有的输入；不会把缺失输入静默替换为真实数据。完整真机验证和全系统最坏栈界限仍未完成。

固定 QEMU 存在 EXT 指令与异步 IRQ 交叠的已知模型问题，相关 CPU 修复仍独立验证，未在本分支偷偷替换依赖。当前 QEMU 二进制自报 `cd925e5ab4-dirty`；已定位到对应上游提交，但本地 dirty 修改尚不能完整追溯，不宣称该二进制已经从公开源码逐字节复现。


C1571 新增词典接口可在完成默认构建后运行以下类型检查。这些检查编译真实 C／SDK 声明并验证拒绝不兼容接口，不会启动真机或模拟器：

```powershell
python firmware-rebuild/tools/verify_dictionary_app_sdk.py --out dictionary-app-SDK-check
python firmware-rebuild/tools/verify_dictionary_data_sdk.py --out dictionary-data-SDK-check
python firmware-rebuild/tools/verify_dictionary_methods.py --out dictionary-methods-check
```

冻结 C1571 源码 ZIP 的全新构建和 138 组实际对照记录，与本次发布树直接检查分别列在状态和验证文件中。本次发布没有重新执行发布树的完整构建或运行矩阵。
