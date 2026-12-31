# 六个原生子系统的恢复基线

本阶段把原厂实现拆成可分别汇编、统一链接的模块，先保持原厂行为。基于固定 SHA-256 的 9288S 2006-08-02 镜像，不使用 alpha.28 的 Hook 或扩展保留区。输出仍是原厂等价样本，**不含此前新增功能，不作为真机升级包**。

## 模块与入口

| 模块 | 已命名的原生入口／结构 | 本阶段运行检查 |
| --- | --- | --- |
| `desktop.s` | 主桌面 `02040102`、分类 `0203f908`、启动列表刷新 `0204006c`、开始菜单、状态栏、背光、GUI 任务 `0203863e` | 原生工具分类触摸路由；时间设置入口与资源管理入口分别核对 |
| `ui_controls.s` | 消息获取／分派、窗口创建销毁、Dialog、8 类已查询的控件过程；窗口／队列前缀 | 实际查询 button/static/edit/listbox/combobox/progressbar/toolbar/treeview 回调；运行设置、资源管理窗口 |
| `resource_manager.s` | 原厂程序 `0206e018`、窗口过程 `0206da0c`、FileDialog `0205b958`、30 项 FS API | 实际 FAT16 初始化、打开／读取／关闭 TEST.TXT；触摸打开原厂资源管理，绘制 A 盘列表后关闭 |
| `usb.s` | 原厂程序 `02043408`、任务 `020832bc`、IRQ `020839c0`、类请求 `02085db8`、CBW/SCSI、原始扇区入口 | 实际执行 GET_MAX_LUN、CBW 解码、INQUIRY 和非法请求拒绝；控制寄存器和报文为隔离夹具 |
| `system_settings.s` | 原厂程序 `0205fae6`、窗口过程 `0205f73a`、设置分派 `02061b6c`、时间设置 `0206b0fa` | 触摸打开／绘制／关闭系统设置和时间窗口，不确认参数修改 |
| `background_tasks.s` | 57 项 ROS API、72 字节 TCB、tick、CPU 锁、空闲／音频任务 | 读取 GUI／USB／音频／空闲任务槽；在真实 GUI 任务执行 get_tid/dly_tsk，确认 tick 推进并返回同一任务 |

这些文件是从控制流和依赖关系分组的原生汇编，不能当作原作者的源文件边界。跨模块共用实现放在 `shared.s`；尚未分类的机器字放在 `unclassified.s`。共享依赖不会复制到每个模块。

## 参与编译的源码与接口

- `profiles/subsystems-9288s.json` 固定模块入口、FS/GUI/ROS 表项、全局状态地址和来源。输入哈希、表偏移、表中原值及符号对应关系必须通过校验。
- `tools/native_flow.py` 恢复分支、延迟槽、局部常量间接调用，并识别带上界检查的 GNU33 跳转表。存入内存的代码地址只标作“候选回调”；动态调用和无法解析的边明确记录。
- `tools/rebuild_subsystems.py` 生成并实际编译六模块、共享／未分类区、557 项 C API 表和 19 条 C 程序记录，再生成 ELF、机体、KNL 长度与校验。
- `src/kernel/abi/native_subsystems.h` 提供部分有类型的调用声明，以及消息、窗口前缀、任务槽、CBW/CSW 等结构。使用 C33 编译器检查大小与字段偏移。`opaque` 字段仍不透明；前缀类型不能用作完整对象分配。
- `flow_macros.inc` 对已识别分支用符号表达式重新编码，保留原厂 EXT 未使用位。不能直接把所有长调用换成 LLVM 默认拼写；第一阶段已经记录过编码差异。

**GUI SDK 与这版 ROM 的表布局并不完全一致。** 未核实的 GUI 表项保留 `unknown_slot_XXX` 名称，5 个空槽继续为零。FS 30 项和 ROS 57 项保留各自布局；SDK 名字不作为 GUI 偏移的替代证据。

较大的 `02000e54–0209a000` 指令视图包含数据。控制流遍历采用 `02099016` 为已确认的代码末端，后续查找表和字符串不会因为数值像地址就自动成为回调。分类仍需人工核查，不公布“C 源码恢复百分比”。

## 构建与验证

```powershell
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python -m unittest discover -s firmware-rebuild/tests -v
python firmware-rebuild/tools/test_native_usb.py
python firmware-rebuild/tools/test_subsystems_runtime.py --nand <原始NAND备份> --case abi-ros --out firmware-rebuild/build/stage2-abi-ros
python firmware-rebuild/tools/test_subsystems_runtime.py --nand <原始NAND备份> --case settings --out firmware-rebuild/build/stage2-settings
python firmware-rebuild/tools/test_subsystems_runtime.py --nand <原始NAND备份> --case resource --out firmware-rebuild/build/stage2-resource
```

生成文件位于 `build/subsystems/`：六模块 `.s`／`.o`、共享／未分类汇编、引用宏、C 表、链接脚本、ELF/map、`kernel-9288s-subsystems-rebuilt.bin`。`procedures.json.gz` 保留逐过程证据；`switch-tables.json` 保留跳转表上界与目标；`module-sections.json` 记录无缝覆盖的原地址区间；`subsystems-validation.json` 记录范围与限制。

22 项单元检查覆盖错误入口／表项拒绝、代码地址 EXT 的无符号拼接、分支编码保留、跳转表与代码不重叠、结构断言编译、真实 ELF 符号、六模块和原厂逐字节比较。原生 GUI 回归使用一次性 NAND 副本；资源管理的物理扇区传输另由内存 FAT16 夹具代替，文件系统和窗口实现本身执行原代码。长时间调试用 VBUS 寄存器夹具保持供电状态。

USB 运行检查覆盖软件协议入口，不覆盖 PC 枚举、端点 DMA、电气时序、反复插拔或真机 SD。系统设置检查未保存参数；后台检查不终止系统任务。它们不能替代这些功能的完整真机验收。第一阶段曾观察到原厂 QEMU 早期启动未到桌面，已保留记录，独立启动复测通过。

## 本地包

```powershell
python firmware-rebuild/tools/package_stage2.py
```

该工具把作者源码和本地生成汇编、报告打包；将源码 ZIP 解压到全新无 Git 目录，使用固定私有输入重新构建两个基线、重跑单元检查。原始 NAND、私有工具链和原厂输入不进入源码 ZIP。源码 ZIP 之外的 `generated` 和原厂等价样本含反汇编及原厂字节，仅为本地研究产物，不自动发布到仓库。

## 继续迁移的边界

目前完成的是**固定地址汇编拆分与部分 C ABI 恢复**，并非六套完整 C 实现。过程遍历包含直接调用、局部可证的间接调用和候选回调，仍有动态边、硬编码代码／数据引用及未分类区；分支引用宏中的地址也仍固定。暂不能把任意模块整体搬到新地址。

后续应从各模块入口逐步改写实现、把代码／数据引用纳入统一链接，保留旧应用依赖的固定 API 表和程序记录 ABI，再迁入新的桌面、控件、资源管理、USB Debug、V600／SD、设置和任务管理功能。最终可移除人为固定的扩展分区，但仍受真实装载区、BSS、堆、任务栈及硬件限制。本阶段没有迁入新增功能，也没有改变 alpha.28 的行为或修复其真机现象。
