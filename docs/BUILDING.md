# 构建原厂复原快照

从仓库根目录运行。需要 Python 3.11+、具有本项目 native ABI 的 S1C33 工具链、固定 QEMU；截图工具另需 Pillow。具体身份见根目录 `dependencies.lock.json`。原厂内核由使用者自行提供，本分支不自动下载或分发。

`BBK9288S_SOURCE` 指向 2,523,332 字节 KNL，SHA-256 必须为 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。`BBK9288S_TOOLCHAIN` 指向包含 `bin/clang.exe`、`bin/ld.lld.exe`、`bin/llvm-objcopy.exe` 和 `bin/llvm-readelf.exe` 的根目录，实际 Clang 为 22.1.1。`BBK9288S_QEMU` 指向具备 `bbk9288s` 机器的模拟器。

```powershell
$env:BBK9288S_SOURCE = 'D:\inputs\9288s-kernel.bin'
$env:BBK9288S_TOOLCHAIN = 'D:\tools\s1c33-native'
$env:BBK9288S_QEMU = 'D:\tools\qemu\qemu-system-s1c33.exe'
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python firmware-rebuild/tools/build_system_c.py
```

首次构建资格检查完整 65,536 种编码；缓存和生成物位于被 Git 忽略的 `firmware-rebuild/build/`。`build/baseline/kernel-9288s-native-rebuilt.bin` 为原厂固定布局重建，`build/system-linked/kernel-system-C.bin` 为部分 C 统一链接候选。未恢复代码明确保留；构建成功不代表全系统 C 复原或真机可刷写验收。构建及类型分析会产生较多临时文件，请为独立构建目录预留空间。

真实 SDK 检查另需固定提交 `38dd15f810dc69e12d754aa4d40480650dc20b5e` 的 `vendor/Down_Include`，通过 `BBK9288S_SDK_INCLUDE` 指定；逐文件哈希受 profile 约束。在默认构建完成后运行：

```powershell
$env:BBK9288S_SDK_INCLUDE = 'D:\sdk\vendor\Down_Include'
python firmware-rebuild/tools/verify_typed_callbacks_runtime.py
python firmware-rebuild/tools/audit_c_stack.py
python firmware-rebuild/tools/audit_ros_core.py
python firmware-rebuild/tools/verify_dictionary_methods.py --out Open-contract-check
python firmware-rebuild/tools/verify_dictionary_count_methods.py --out Count-contract-check
python firmware-rebuild/tools/verify_dictionary_app_sdk.py --out dictionary-app-SDK-check
python firmware-rebuild/tools/verify_dictionary_data_sdk.py --out dictionary-data-SDK-check
python firmware-rebuild/tools/verify_dictionary_selector_sdk.py --out selector-SDK-check
```

部分工具要求输出目录尚不存在，复测时使用新目录并保留先前失败。完整主机测试集中含有依赖历史产物和旧数量的诊断检查，未全部通过；本次实际运行列表、跳过和失败记录见 [发布验证](PUBLICATION_VALIDATION.json)，不把历史全集当作已通过的门。

固定 QEMU 二进制自报 `cd925e5ab4-dirty`，已定位上游提交，但 dirty 修改尚未完整追溯；本分支未替换该依赖，也不声称它能从公开源码逐字节复现。EXT／异步 IRQ 等模型限制及各批验证边界见 [验证范围](VALIDATION.md)。
