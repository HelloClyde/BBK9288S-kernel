# BBK 9288S · 模块化源码

[功能导航](src/README.md) · [构建说明](../docs/BUILDING.md) · [验证范围](../docs/VALIDATION.md)

以下说明保留 C1649 历史版本的记录。当前目录按功能重新划分，原厂工程的实际目录结构未知。

## C1649 original-only publication

Current checkpoint: C1649, partial original firmware recovery. Product source and profiles match frozen source ZIP `9e28fde58c7fe1dd73cbdf6936e0937983d6ce5122b297a498da535fbc9e6ce7`. Main and moved fresh builds reproduce 684 artifacts. Compatibility4033, ROS first dispatch and Count11/256-per-role checks pass in the frozen source tree. Other new runtime domains, full-system recovery, complete stack bounds and device acceptance remain open. The branch adds no upgrade features. See [current validation](../docs/VALIDATION.md) for publication-tree checks and preserved failures.

The following checkpoint notes are historical and describe their respective source freezes.

# BBK 9288S original-firmware C reconstruction

Current local candidate: C1612 original-UI integration, NOT ACCEPTED. Main/moved builds, typed/SDK checks, parent138, whole-image MultiEdit11 and real-table mapping24 pass. UI23 normal execution and pixels agree in all three complete images; its saved internal-address comparison still exits1. Separate actual-writer/window-lifetime evidence for cases0/20 supports13 exact typed-identity comparisons, with raw failures preserved. Full23 chronology and source-ZIP fresh rebuild were pending at this source freeze; full call stacks, remaining native paths and real-device behavior remain open. See [C1612 limitations](C1612_UI_INTEGRATION_WIP.md). The separately verified C1571 data checkpoint is documented in [C1571 scope](C1571_DICTIONARY_DATA.md).

The following earlier snapshot notes are historical and do not define the current checkpoint.

# 9288S 原厂内核重建工程

本快照为 **C1119 合并候选，尚未完整验收**。统一构建包含1,119个原厂入口、202个提供算法实现的C编译单元（另有运行表和原生元数据编译单元），C模块212,000字节。相对C1072加入字体生命周期26、DrawTextEx及文本布局13、扩展位图绘制8，共47个原厂入口；47个新增入口均有正向三路覆盖，合并后1,984条字体、排版及位图普通记录通过。661处ROM位置及94个普通回调字段已校验，没有新增未批准分支溢出，没有新增业务汇编。

这是选定族的验证；全量GUI、完整差分和本归档全新目录构建尚未验收。仍有原厂机器码、未恢复应用和动态引用；完整任务栈及9288S／V600真机未验证。必要CPU汇编仍为3,274字节。BlitGlyph自身栈224B（原厂52B），DrawTextEx自身栈164B（原厂128B）；这些不是完整调用链栈界限。原始NAND／原厂输入、已验收C841包及alpha.28保持独立。

镜像SHA256：`d77bf7dbed0d6949227f066f34ab10ec742b3205103058599db4f5b2d93790ea`。LLVM链接参数改用响应文件以支持Windows长参数；208个既有对象的实际直接链接／响应文件链接ELF及机体逐字节相同。C1072的7,345条记录是历史证据，不能记作C1119完整回归。

<!-- C1119_STATUS_END -->

以下为C1072及更早批次的历史说明，不代表当前候选验收。

本源码快照为 **C1072 合并候选，尚未完整验收**。当前统一构建包含 1,072 个原厂入口、193 个 C 编译单元，模块 203,960 字节；必要 CPU 汇编仍为 3,274 字节，没有新增汇编。相对上一合并候选新增 FillBox 和同步字节拷贝驱动，保留字体缓存 DC 的 EXT 立即数修复。选定的绘图、位图拷贝、窗口移动及字体合计 7,345 条三路回归通过；这不是全部入口或完整系统的验收。完整 GUI、全量差分、干净源码归档及真机验收仍须单独核实。镜像 SHA256 为 `1bf96ead226b5ab93f3850a47810ba48fd52635a2442a6085827fcf11b1ca541`。

已验收的 C841 本地包及 alpha.28 固件保持不变。候选仍有原厂机器码依赖及未恢复的动态路径；入口数量不是全系统完成百分比。BlitGlyph 单函数栈为 224 字节（原厂 52 字节），单函数栈审计不代表完整任务调用链界限。字体生命周期、DrawTextEx 与 Bitmap 的独立后续分支尚未合入本快照。

以下 C841 及更早段落为历史批次说明：[C841 范围和限制](C841_RECOVERY.md)另列。C841 模块为 141,636 字节，138 个实际编译单元，257 个恢复 API 槽；不能将其验收结论沿用给 C1072。

已验收的 C317 快照整合了窗口类、标题池、矩形／区域、DC、几何／输入／绘制及可见区域 C 实现，配置共 317 个入口。[本批范围与两项明确的输入修正](GUI_SERVICES_RECOVERY.md)单列正常路径对照和原厂未定义行为。真实 ABI 对照已确认此前等待超限是测试在两次 GUI 调用之间错过唤醒；协调探针现在在一次调用中先注册闹钟再等待，仍执行真实调度器。旧失败和对照证据保存在 `build/analysis/gui-core-ABI-diagnosis/`。本批最终验收以 `reports/system-progress-validation.json` 为准。

此前 C190 基线的镜像为 `fc7e895083d8…`，源码归档 `ebe0d75bca77…`，全新目录重建一致、27,200 组对照及 72 项测试通过。本批 317 入口配置的完整验收单独记录，不能沿用旧基线的通过结论；全系统 C 恢复和真机验收均未完成。

当前范围已扩大为[全系统 C 重建](SYSTEM_RECOVERY.md)，任务仍在进行。C 实现已连接消息循环与队列、通知内存池、[主窗口](GUI_LIFECYCLE_RECOVERY.md)和[控件生命周期](GUI_CONTROL_RECOVERY.md)、[默认窗口分派及字符翻译](GUI_DEFAULT_KEYS_RECOVERY.md)、[对话框及模态循环](GUI_DIALOG_RECOVERY.md)、[默认对话框／焦点／窗口显示](GUI_FOCUS_RECOVERY.md)、[堆与字节运行库](RUNTIME_HEAP_RECOVERY.md)、[ROS 队列与信号量](ROS_SYNC_RECOVERY.md)、[调度器](ROS_SCHEDULER_RECOVERY.md)、[中断退出／定时回调](ROS_IRQ_RECOVERY.md)、[系统时钟／中断进入](ROS_CLOCK_RECOVERY.md)、[任务等待／唤醒／时间](ROS_WAIT_RECOVERY.md)及[任务控制](ROS_TASK_CONTROL_RECOVERY.md)，本批再扩大到 [GUI 支持服务](GUI_SERVICES_RECOVERY.md)；其余原生代码、动态引用及新增功能迁移仍未完成。ROS 核心 81 个入口及 57 个公开槽已纳入 C 统一构建，覆盖初始化、CPU 锁、事件标志、邮箱、定时器、消息缓冲和内存池；[审计与限制](ROS_MISC_RECOVERY.md)单列保留的 12B 无引用 CPU 片段。采用[按完整服务族整合的验收节奏](RECOVERY_WORKFLOW.md)。阶段 1–3 是此前的可复核基线。

这是独立于 alpha.28 补丁构建器的新工程。当前目标是建立可校验的原厂等价基线，作为后续逐模块恢复、替换和统一链接的起点。它不包含新增桌面、SD／USB Debug、资源管理器等升级功能，不能当作新的升级测试版。

第二阶段已将**桌面、UI 控件、资源管理器、USB、系统设置、ROS 后台任务**拆成六个独立汇编目标文件，并将 FS／GUI／ROS 共 557 个原生 API 槽恢复为参与构建的 C 表。模块、共享函数和未分类区域统一链接，结果仍与固定原厂镜像逐字节一致。恢复范围、原生入口、验证和迁移边界见 [SUBSYSTEMS.md](SUBSYSTEMS.md)。这是可重编的固定地址汇编基线；尚未完成全部 C 实现和任意重定位。

第三阶段另有 [C 恢复实验](C_RECOVERY.md)：背光读写、USB GET_MAX_LUN、CBW 解码这四个函数已改写为 C，直接在原函数地址链接，不经 Hook 或扩展分区。4,033 组输入对照原厂、原位 C 和异址 C，内存／MMIO 结果、R4 返回和保存寄存器一致。该实验固件与原厂代码不同，单独输出；默认等价构建保持原样。

## 已实现

- 使用固定原厂 KNL，重新生成汇编、C 目标文件及 ELF，再从 ELF 生成机体，重新计算 KNL 长度和校验；输出与原厂 2,523,332 字节文件逐字节一致。
- 将全部 65,536 种 16 位编码交给固定 QEMU 解码器和实际 C33 汇编器交叉检查。未知、编译器不支持或重新编码不一致的项明确使用 `.short` 保留，不计作已恢复指令。
- 在 `0x02000e54–0x0209a000` 建立固定地址指令视图：313,558 个机器字中，312,720 个通过助记符重新汇编，838 个明确保留原编码。该范围包含尚未分类的数据，机器字数量不是函数恢复率或 C 源码恢复率。
- 将 19 条内置程序记录恢复成有大小／字段偏移断言的 C 定义。入口使用独立命名符号，经 ELF 重定位生成地址；中间 300 字节负载尚未完成语义恢复，明确作为不透明数据保留。资源管理与时间设置不再靠相邻标签推断。
- 将复位向量、背光及时间设置的五个入口槽恢复为链接器解析的符号引用。
- 不新增 Hook、复位跳板、扩展保留区，也不修改原厂堆起点。

原厂输入 SHA-256：`767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。

## 构建

使用主仓库 `.deps` 中固定的原厂输入、原生 ABI 工具链和 QEMU，或者通过 `BBK9288S_SOURCE`、`BBK9288S_TOOLCHAIN`、`BBK9288S_QEMU` 指定同一版本。工具链变量指向包含 `bin` 的根目录。Python 3.11+；启动截图检查另外需要 Pillow。

```powershell
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python -m unittest discover -s firmware-rebuild/tests -v
python firmware-rebuild/tools/audit_relocations.py
```

生成物位于 `firmware-rebuild/build/baseline/`：

| 文件 | 用途 |
| --- | --- |
| `instructions.s` / `instructions.lst` | 带原地址的汇编及反汇编指令视图 |
| `native_registry.c` | 实际参与构建的 C 程序表 |
| `prelude.s` / `data.s` | 已命名入口槽及未恢复数据区域 |
| `native.ld` / `native.map` | 原厂地址布局与实际链接结果 |
| `native.elf` | 带当前已命名符号的链接产物 |
| `kernel-9288s-native-rebuilt.bin` | 与原厂等价的基线样本 |
| `rebuild-validation.json` | 整包逐字节比较、来源和边界报告 |
| `opcode-validation.json` | 65,536 种编码的资格检查 |

`.incbin` 只用于明确尚未恢复的区域；不会把整个原厂镜像复制出来冒充重编。生成的原厂数据和反汇编保存在被 Git 忽略的 `build/` 中。

## 原生界面检查

```powershell
python firmware-rebuild/tools/test_native_runtime.py --nand <原始NAND备份> --case 3 --out firmware-rebuild/build/runtime-3
```

用例 `0` 到 `5` 对应原厂工具分类六个图标，另有 `time-caption` 检查时间设置标签。测试通过原生桌面的工具标签和 QMP 触笔输入到达程序入口，不注入目标函数地址。非时间程序在入口断点停止；包括格式化在内的这些程序不会继续执行。时间设置执行真实窗口创建和关闭，不确认时间修改。原始 NAND 只读，测试用独立副本；六项入口检查不代表六项应用功能已完整验收。

首次标签用例曾在工具选择前未到原厂桌面；保留失败日志，独立副本复测通过。继续保留原厂／QEMU 的早期启动边界，不以单次通过声明冷启动稳定性。没有刷写真机。

## 已发现的重定位问题

`audit_relocations.py` 对当前已命名的 27 处长调用实际汇编和链接。它们的解码目标全部正确，但仅 7 处保持原编码；20 处由 LLVM 采用了不同的 EXT 位拼写。第一处非延迟调用分别用原编码和 LLVM 编码在 QEMU 单步执行，均到达 `0x02008428`，尚未执行被调函数。

因此当前基线保留原来的分支编码字段。符号长调用不能在要求逐字节一致的构建里直接批量替换；先解决编码保留及完整重定位引用，再移动原厂函数。这个检查不是完整控制流／重定位清单，也没有验证真实 CPU。

## 后续迁移

1. 在已拆分的六模块基础上，继续确认间接回调和数据引用；将确认过的函数逐个改写为有类型的 C。
2. 将程序名称、图标、入口和触摸命中统一到可维护的数据结构与实现中。
3. 让替换模块参与统一链接，保留旧应用依赖的固定 API 出口；逐项移除相应 Hook。
4. 迁移现有 SD、USB Debug、桌面、设置与资源管理功能，并计算代码、资源、BSS、堆和栈预算。

当前原厂数据区和部分代码仍保留在原地址，尚不能任意整体搬动。这份基线证明可以无损重建，不代表已经完整恢复原厂 C 源码，也没有完成新增功能迁移。新功能最终可摆脱人为固定的 256 KiB 分区，仍需服从装载范围和实际运行内存预算。
