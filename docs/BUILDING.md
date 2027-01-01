# 构建原厂系统还原版

本页适用于 `original-firmware-c` 分支的 R8 公开源码。运行环境为 Windows，验证时使用 Python 3.11.5、pyelftools 0.33、定制的 S1C33 native ABI 编译器和 QEMU。处理截图的工具另需 Pillow。依赖身份以[固定清单](../dependencies.lock.json)为准。常规 LLVM 和 QEMU 可能缺少本机型支持，未证明能从公开的上游源码逐字节复现全部依赖。

## 检查源码目录

克隆后切换到 `original-firmware-c` 分支。历史标签 `v0.3.0-recovery.2` 对应此前的模块化版本。以下命令无需 SDK 和原厂输入。

```powershell
python -B firmware-rebuild/tools/modules.py --check
python -B firmware-rebuild/tests/test_source_modules.py
```

`--find` 可以查找路径、函数名或原厂地址。对照构建会为依赖原目录布局的工具生成临时输入，结束后自动清理。只需编辑 [src 目录](../firmware-rebuild/src/README.md)里的源码。

## 一次构建两种布局

从新检出的仓库根目录运行以下 PowerShell 命令。示例把私有输入放在仓库旁的 bbk-inputs 目录。把文件和目录改为你的实际位置。SDK 的 Down_Include 取自 [38dd15f](https://github.com/HelloClyde/BBK9288S-sdk/tree/38dd15f810dc69e12d754aa4d40480650dc20b5e/vendor/Down_Include)。原厂内核的字节数和 SHA-256 必须与清单相符。

```powershell
python -m pip install pyelftools==0.33
$inputs = Resolve-Path ..\bbk-inputs
$env:BBK9288S_SOURCE = Join-Path $inputs '9288s-kernel.bin'
$env:BBK9288S_TOOLCHAIN = Join-Path $inputs 'toolchain'
$env:BBK9288S_QEMU = Join-Path $inputs 'qemu\qemu-system-s1c33.exe'
$env:BBK9288S_SDK_INCLUDE = Join-Path $inputs 'Down_Include'
python -B build-recovery.py
python -B firmware-rebuild/tests/test_r8_images.py
python -B firmware-rebuild/tests/test_r8_branches.py
```

编译器根目录下应有 bin 子目录，含 clang.exe、ld.lld.exe、llvm-objcopy.exe、llvm-readelf.exe 等。构建入口校验原厂输入、编译器和 QEMU 摘要，使用 SDK 头文件执行接口检查。脚本会保留失败日志和已有构建目录。复测请使用新的检出目录。

日志在 firmware-rebuild/build/recovery-logs 下。两套布局分别使用 system-linked 和 system-moved。各布局的 kernel-system-C.bin 是对照镜像。精简镜像位于 guest-reduced 下对应布局的 guest-only.knl。脚本按 [R8 公开版清单](recovery-r8.json)核对四份文件的长度、SHA-256 以及日历和绘图共用的 128 字节只读数据。不包含实机测试，也不会自动运行记录在案的所有模拟器专项。

第二条命令从每个 ELF 的有效区段重建镜像主体，并逐字节比对文件。它同时检查日历和绘图数据的地址、长度及只读属性。第三条命令检查 C33 编译后比较指令与条件跳转之间的标志位。后两条命令都需要已生成的 `guest-reduced` 目录。如果显示 `skipped`，请先检查构建结果。

## 修改源码

构建入口用于复现固定版本。需要改动实现或布局时，可按[独立链接](../DIRECT-C.md)、[离线重编](../firmware-rebuild/RESOURCE-BUILD.md)和[开发构建](../firmware-rebuild/PORTABLE-BUILD.md)准备自己的输入。不要将原厂文件或私有资源目录加入 Git。

## C1741 历史命令

下面的旧验证及输入示例只针对 C1741。最新结果见 [R8 记录](VALIDATION-R8.md)。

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

## C1741 八门及可移植音频回调复测

以下从新检出目录运行，依赖变量沿用上文。输出日志与本机收据保存在被忽略的 build 下；收据由下面实际成功执行的八门生成，不能复制他人目录的已通过收据冒充本地执行。

```powershell
$repoRoot = (Resolve-Path '.').Path
$logRoot = Join-Path $repoRoot ('firmware-rebuild/build/gates-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $logRoot | Out-Null
$gatePlans = @(
    @{label='main'; argv=@('firmware-rebuild/tools/build_system_c.py')},
    @{label='typed'; argv=@('firmware-rebuild/tools/verify_typed_callbacks_runtime.py')},
    @{label='own-stack'; argv=@('firmware-rebuild/tools/audit_c_stack.py')},
    @{label='metadata'; argv=@('firmware-rebuild/tools/preflight_oracle_metadata.py')},
    @{label='ROS-audit'; argv=@('firmware-rebuild/tools/audit_ros_core.py')},
    @{label='Open-contracts'; argv=@('firmware-rebuild/tools/verify_dictionary_methods.py')},
    @{label='Count-contracts'; argv=@('firmware-rebuild/tools/verify_dictionary_count_methods.py')},
    @{label='moved'; argv=@('firmware-rebuild/tools/build_system_c.py','--out', (Join-Path $repoRoot 'firmware-rebuild/build/system-moved'),'--c-address','0x2397000')}
)
$gateRows = @()
foreach ($gate in $gatePlans) {
    $logPath = Join-Path $logRoot ($gate.label + '.log')
    $gateArgs = $gate.argv
    & python @gateArgs *> $logPath
    if ($LASTEXITCODE -ne 0) { throw ('Failed: ' + $gate.label + '; log: ' + $logPath) }
    $gateRows += @{label=$gate.label; exit=0; log=$logPath; sha256=(Get-FileHash -LiteralPath $logPath -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$localReceipt = @{
    result='PASS_C1741_UNIFIED_LOCAL_EIGHT_GATES'; source=$repoRoot
    profile_sha256=(Get-FileHash -LiteralPath 'firmware-rebuild/profiles/system-c-recovery-9288s.json' -Algorithm SHA256).Hash.ToLowerInvariant()
    steps=$gateRows
}
$receiptPath = Join-Path $repoRoot 'firmware-rebuild/build/unified-build-validation.json'
[IO.File]::WriteAllText($receiptPath, ($localReceipt | ConvertTo-Json -Depth 8), [Text.UTF8Encoding]::new($false))
$runOut = Join-Path $env:TEMP ('BBK9288S-PhysicalMMIO-codec1741-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python firmware-rebuild/tools/test_codec_callbacks_scoped.py --source $repoRoot --out $runOut --build-receipt $receiptPath --execute
```

默认不带 `--execute` 时只检查准备参数，不编译调用端、不启动 guest。执行模式固定核对原厂输入、QEMU、七个相邻 DLL、构建／源码／日志身份；运行三台独立 RAM 介质模拟器，不传 NAND 镜像。本次发布目录已实际复跑 306 个限定场景，见 [发布目录验证](PUBLICATION_VALIDATION.json)。

范围仍仅为回调输入、错误守卫、Status64B 和三类 Close；不证明完整播放任务、原始系统向量写入、ADP 文件收尾、硬件 DMA 或真机。输出目录必须新建，失败记录不覆盖。原始 R2 和移植时首次缺失旧传输导入的失败另有记录；发布稿使用本分支的 `rsp_transport`。
