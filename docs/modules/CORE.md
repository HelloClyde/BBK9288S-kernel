# C1741 核心模块与验收审计（2026-12-13）

当前是可统一构建、保留原厂输入的 C 恢复工作稿。它不是全系统 C 恢复完成，也不是已验证可直接替代 alpha.28 的真机固件。以下数字是实际清单和测试数量，不是完成率。

固定源包 SHA：`c7dd6e42c50bb75e6d567ea77dc9f85500e5502639cf4916f1b17d0e23331ec1`；profile SHA：`8a131f37ace5c6f7ac778cf65d27a89a36f3da5bbfdf2142df8b8f5cc2f6b13e`。源包1276个文件，全部与冻结inventory及当前源目录逐SHA一致。

## 清点口径

1741 个原厂选定入口分布于357个含函数的 C 源文件；再加 `fs_physical_operations.c` 这个80B、2×10槽的纯只读数据 TU，得到每布局358个 C 对象。另有5个同TU普通 C ABI 适配器和1个 IRQ finish CPU support；它们不作为新增原厂入口重复计数。

| 源码分组（互斥） | 含函数源文件/TU | selected原入口 |
|---|---:|---:|
| RTC／闹钟基础服务 | 6 | 25 |
| 音频控制／音量／Codec回调 | 3 | 25 |
| 输入／笔迹／背光基础 | 12 | 32 |
| GUI／桌面／控件／状态栏 | 182 | 874 |
| 启动数据／运行库初始化／开机标志 | 3 | 3 |
| 词典及其内置控制器 | 23 | 114 |
| 资源管理／文件对话框 | 16 | 57 |
| 文件系统／NAND／物理操作 | 41 | 161 |
| 运行库／数值／格式化／堆内存 | 16 | 73 |
| 启动器／原厂USB应用 | 10 | 43 |
| ROS调度／任务／同步／定时／资源池 | 13 | 81 |
| 设置／时间应用 | 14 | 120 |
| USB协议／控制器／USB任务 | 18 | 133 |

完整357个源文件及各入口数见JSON的 `all_selected_source_counts`。分组按源码归属；一个大状态栏函数和一个单字节getter同样各算一个入口，所以不能拿入口数估算全系统百分比。

## 启动、ROS与后台任务

已选启动相关3个入口是 Data1复制、运行库/控制台/堆初始化、开机警告位getter。Data1实际从 `0x225270C` 复制到 `0x2380000..0x2395978`。这不覆盖复位向量、bootloader、整机时钟/内存硬件启动、完整上电调用链及关机/待机/唤醒。Exit/Spin也未选入。

ROS共有13个C源文件、81个原入口。其中调度/任务18、同步等待/IPC29、时钟/IRQ/CPU锁8、资源池/定时/杂项26。就绪/等待/定时链表、TCB状态、信号量、事件标志、邮箱、消息缓冲、内存池和调度选择政策已有C实现；CPU帧保存与返回另有明确汇编边界。

| ROS源文件 | 原入口 |
|---|---:|
| `ros_clock.c` | 2 |
| `ros_flags_mailboxes.c` | 9 |
| `ros_init_cpu.c` | 3 |
| `ros_irq.c` | 3 |
| `ros_memory_pools.c` | 16 |
| `ros_message_buffers.c` | 7 |
| `ros_misc_services.c` | 3 |
| `ros_scheduler.c` | 3 |
| `ros_sync.c` | 7 |
| `ros_task_control.c` | 10 |
| `ros_task_lifecycle.c` | 5 |
| `ros_timer_services.c` | 7 |
| `ros_wait.c` | 6 |

本轮ROS静态审计覆盖原范围 `0x209252A..0x2095212`：81个入口、894条静态参考、334条入口参考及57个ROS导出槽均指向实际C；未发现已分类范围内的外部直接构造/寄存器跳转。仍保留 `0x2094E9A..0x2094EA6` 的12B未分类CPU序列，未发现已知静态入边，未把它宣称为必要汇编或可安全删除。该审计不证明动态RETI帧、回调目标、并发竞态和中断嵌套全部闭合。

底层ROS任务服务恢复不等于所有系统后台任务都恢复。构建中的 `background_tasks.o` 等分区对象仍承载原厂保留部分；不能凭这个对象名声称后台任务程序或新任务管理器已由C重建。

## 必要CPU边界与普通机器码依赖

profile明确声明101个CPU边界：ROS57、USB8、GPIO/ADC IRQ1、软浮点架构寄存器帧31、整数商余寄存器帧4。实际模板审计为3194B主边界，加104B `native_ros_irq_finish`，共3298B；其中3个USB HALT/IE叶子只有CPU汇编，其余98个边界进入具名C政策/供应者。`fs_dma_copy.c` 另有两个很小的PSR进入/恢复helper。3298B是这批已声明边界的预算，不是整镜像所有汇编的总量，更不表示原厂保留机器码全属必要CPU指令。

RETI、PSR/IE、SP切换、ALR/AHR及完整寄存器帧需要这些边界；调度、队列、等待策略和算术政策位于C。所有边界是否已经达到全系统“最小汇编”目标仍未验收。

仍有19个显式native import名字：16个代码名字（14个不同地址）和3个数据名字。代码范围包括启动器刷新/音频、设置后台、GUI电源事件控制器、词典详情/列表/视图控制器、低地址 `0x74` 显示启动供应者、运行库退出后端 `0x209716E`。完整映射见JSON。重复别名不应重复算函数；这也不是全部剩余函数数。未选原厂函数、动态回调和内部入口仍可能通过原镜像保留路径执行。

当前whole报告明确 `old_implementations_retained=true`、`unresolved_dynamic_references_exist=true`。26个未分类ROM值匹配保持原状；12条旧软比较内部CALL原字节保留并单独标为legacy-only，对应14个C body审计，不能把这12条说成已经重定位的C边。

## 运行库、堆内存与ABI

普通堆/内存4个源文件25入口覆盖分配释放、描述符移动、块大小/统计、内存/字符串及memset。数值、软浮点、格式化、控制台等也已选入；详见JSON。历史除法命名与真实signedness有差异，保持既有符号映射，以实际policy/ABI合同为准。

C33参数R6..R9、32位指针/int/long、架构帧及显式RETI合同分别处理。普通C适配器用于时间API槽、RTC旧字指针、旧变参地址及USB块读写返回型别；不能拿同宽机器字代替函数名义类型一致性。私有Codec为 `int(int)` / `int(int,void*)`，公开Audio BOOL仍为short。GUI构造为52B并使用真实typed WNDPROC。

主布局C模块起于 `0x2396000`，长339848B，末尾 `0x23e8f88`，堆起点 `0x2400000`；原初始化RAM止于 `0x2395978`。这是当前链接预算，不是已证明所有任务/回调/IRQ共用堆栈安全。

own-stack审计检查1741个入口的实际指令、自有帧及pushn/延迟槽；最大已见自有帧3168B（`native_filedlg_CommitSelection`）。它假设callee ABI平衡，不包含完整调用深度、递归、中断叠加和所有native帧。ADP Close自有84B，对比原76B增加8B，完整栈预算仍OPEN。

## 统一构建、重定位和实际测试范围

主/移位布局8门全部通过：main、typed、own-stack、metadata、ROS-audit、Open-contracts、Count-contracts、moved。本审计重新核过8个日志SHA。主布局8084条C相对调用审计，1处修正，未批准的分支溢出0，772个有来源的ROM指针槽验证；入口跳板0。构建仍含原镜像保留部分。

Status新增门在每布局的whole/probe ELF分别核9个真实FUNC、2个构造器及40/42字节位点的实际回调地址；Codec门分别核16个真实FUNC、8个真实普通C供应者、7/8/9重定位位点和CALL/CALL.d opcode，以及修正后实际CALL目标。两布局各2个ELF，Status共4、Codec共4。它们证明链接/型别/地址归属，不自动等于GUI或音频生命周期运行通过。

Fresh已实际完成：同一次干净源包解压/65536 opcode重新qualification（decoder停机，qualification阶段不执行CPU）/8门，旧对象或native cache未复用；358个C对象/布局，403个全部二进制产物/布局，共806个名称/大小/SHA完全一致。本审计再次检查11个fresh日志SHA及当前806个产物文件。806是包括C对象、原镜像分区、ELF/bin等在内的产物数，不是806个恢复模块或新测试。

Codec R2实际306场景通过：原厂/主C/移位C各102；每角色64个guard、8种Status×两handle×两种输出对齐=32个成功状态、PCM/MIX/MP3 external-source三类Close×两handle=6。输入是明确test-owned槽和由真实allocator分配的context，使用真实Data1、ROS初始化、堆及普通C供应者；检查调用前source128快照不变、64B输出/周围哨兵、sem96/heap20基线、真实free、callee-save/SP、镜像/owner/lease恢复、空IRQ/空cwd及资源退出。三角色102行严格一致，R2驱动SHA匹配。R1失败记录仍保留，不计为通过。

这些306场景不覆盖另外5家Codec的成功析构、ADP文件/头部写入、AudioOpen/运行时向量写入、后台音频worker或完整资源生命周期；64B的PCM调用走真实DMA-copy供应者的CPU小拷贝分支，不覆盖DMA引擎。无负handle分配域或物理硬件通过的结论。typed门中的两个真实间接guest调用是另一项既有窄域验证，不能说成全系统运行。

## 适合进仓库与应排除的内容

适合提交冻结源包中的维护性C/H、profiles、构建/链接/ABI/ownership/audit工具、依赖lock、LICENSE与范围说明，以及可移植测试源码、源清单/工具及产物SHA、精简验证摘要。源包中的56B `tests/fixtures/launcher-flow/app.bin` 是固定小测试输入，可作为明确例外保留。

应排除 `.deps` 的编译器/QEMU/DLL/厂商SDK有效载荷、原厂固件及NAND备份、生成固件/original-body.bin、ELF/o、原厂incbin/反汇编载荷、AST与decoder缓存及大日志。源码/验证资料中的个人Ctemp/E路径不能作为公共可移植接口；原始取证记录保持不变，发布副本改为相对路径/参数和SHA引用。

本轮混合扫描到49个文本源/资料文件有盘符路径，包含学习机A/B盘业务路径和通用Windows默认路径，不能全部当成主机路径错误或改写；逐文件行号在JSON。应重点区分个人Ctemp/E工作区引用。`config.py` 使用ROOT和 `BBK9288S_*`，可以移植；本机fresh驱动、INPUT-PINS和本地Codec R2驱动有固定Ctemp/旧FS harness位置，需要单独CLI/最小launcher发布稿。

重建仍需要由使用者提供锁定原厂输入。源包公开不代表已获得“只从C源生成、不含原厂业务机器码”的验收。

## 全系统验收缺口

还需普通native依赖清零、动态/内部入口与代码数据归属闭合；复位启动和电源/待机/关机/唤醒及其余内置/后台程序纳入已选统一C；全部向量/回调初始化与生命周期；去掉原业务机器码的最终C链接；跨调用/任务/IRQ的栈、堆和bank预算；真实GUI/FS/USB/ROS/音频整合负载及断电持久化/冷启动；BBK9288S和BBK V600真机验证。当前不报告完成百分比。

## 证据仍存在与关键SHA

| 资料 | SHA256 |
|---|---|
| sourceZIP | `c7dd6e42c50bb75e6d567ea77dc9f85500e5502639cf4916f1b17d0e23331ec1` |
| profile | `8a131f37ace5c6f7ac778cf65d27a89a36f3da5bbfdf2142df8b8f5cc2f6b13e` |
| unified | `84b497a2e43a9cf13a1f599e0b73e922e9a77b9c66cc726a42572e8cde6d50cb` |
| fresh | `954a571587f192f5164b06e493a24445a85eeaabb08ba9dc1334b55011b5b3e7` |
| runtime_R2 | `03e13cf3f1290f64635822701b6d982c82483cd1773b27ca8eb8e63c27c0b63e` |
| runtime_driver_R2 | `dd42406d2ea095a65569b42f9cd97a1ef25f0a9fdc2eee8e3e1c16dbd26d3566` |
| ROS_audit | `dcd2ac7bb0e0726085d406efe9e873b55e77171f3d0cf135364ad21fbd214e38` |
| own_stack | `c3266daa7f7888c0835d004bd30764731d19ec3b08dd9e9c12bf701b29e8bf02` |

本次只读检查：20/20项通过；计数、哈希与例外见 [CORE.json](CORE.json)；本机取证路径以来源标识保留。未恢复代码、未编译、未链接、未启动VM、未改冻结源或global journal。
