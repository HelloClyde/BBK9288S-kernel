# C1741：存储、USB、显示输入、电源与音频现状

审计日期：2026-12-13。本报告整理既有冻结源码与验证结果；恢复目标仍暂停，整理报告没有新增恢复、编译、链接、VM 或真机测试。

## 固定来源与统计口径

C1741 选入 **1,741 个原入口**，不是完成率，也不是 1,741 条业务链或实物行为全部验收。原厂保留代码、未恢复的普通供应者和动态引用仍存在。这份公共源码是可统一构建的 C 恢复工作稿，不能当作已经摆脱原厂机器码、可直接替代 alpha.28 的固件。

- [冻结 profile](../../firmware-rebuild/profiles/system-c-recovery-9288s.json) SHA256 `8a131f37ace5c6f7ac778cf65d27a89a36f3da5bbfdf2142df8b8f5cc2f6b13e`。
- 冻结源包来源标识 `C1741-frozen-source-WIP-r1`，SHA256 `c7dd6e42c50bb75e6d567ea77dc9f85500e5502639cf4916f1b17d0e23331ec1`；本公共树发布选定源码和摘要，不附原完整封包或原厂机器码/二进制。
- [统一构建摘要](../validation/C1741_UNIFIED_BUILD.json) 与 [冻结源包全新构建摘要](../validation/C1741_FROZEN_FRESH.json)：8 项门禁通过，806 项产物相同，每布局 358 个 C 对象，1,276 个源码输入未改变；两个指定的类型化间接调用已执行。该 fresh 运行没有新增 FS、Status 或 Codec 整链运行。
- 全系统 `whole_system_C_complete=false`。原链接审计来源标识 `C1741-system-C-build-validation`，SHA256 `a84d7ff28b1ca42f89124288e7f57e34c4542c533f6de2ed4dbe654889deb609`；其中明确原实现保留和未解决动态引用，完整历史审计未附在此公共报告。

## 已选 C 的模块清单

| 模块 / 本报告统计范围 | 已选原入口 | C 源文件组 |
|---|---:|---:|
| 逻辑文件系统 / 格式化 / 块与 DMA 支持 | 127 | 32 |
| 物理 NAND / ECC / 映射与分配 | 34 | 9 |
| USB 控制器 / EP0 / BOT / CBI / SCSI | 133 | 18 |
| 原厂 USB 应用和连接面板 | 7 | 2 |
| 帧缓冲 / GAL / GDI / 位图 / 屏幕传输 | 147 | 35 |
| 按键 / 触摸坐标 / 事件采集与队列 | 42 | 7 |
| 输入 IRQ70 入口 | 1 | 1 |
| 手写采集 / 归一化 / 特征与识别 | 18 | 6 |
| 触摸校准数学与像素辅助 | 6 | 2 |
| 9288S 背光开关和 LCD 亮度串行输出 | 6 | 2 |
| 电源状态图形 / 闹钟状态辅助 | 2 | 1 |
| RTC / 日历 / 闹钟文件及选择辅助 | 25 | 6 |
| 原厂设置记录持久化 | 6 | 1 |
| 音频控制 / 音量 / Codec Close 与 Status | 25 | 3 |

显示 147 项仅统计帧缓冲、GAL/GDI、位图、几何、屏幕保存恢复和传输；不包含窗口控件、字体和文字布局。输入 42 项包含 `keyboard_override.c`；4 项 GUI IME keyboard 不计入此行。手写识别 18 项与校准 6 项单列。`gui_power_status.c` 的 2 项是图形/状态辅助，不能视作休眠、关机或供电策略已经恢复。

逐个源组、源码链接和入口数见 [IO.json](IO.json) 的 `modules[].sources`；该清单由冻结 profile 自动统计，没有按旧封包标题猜测是否已合入。

### 文件系统、NAND、SD

逻辑文件系统 127 项分布在 32 个 `fs_*` 源组，包含路径、打开/关闭/读写、目录增删改、枚举、属性、FAT、长文件名、缓存、挂载、格式化和块/DMA辅助。物理 NAND 34 项分布在 ECC、初始化、映射扫描、分配、扇区读取、区间写入和 NAND 读写/检查共 9 个源组；两层合计 **161 项 / 41 组**。

C1716 已在 factory/main/moved 三个完整镜像中，用模型 RAM NAND 真正走过整片格式化、挂载和限定文件操作，进度回调每角色实际进入并返回 100 次，最终后置条件通过。它没有指定原始 NAND 输入，也没有使用结果/PC/回调替代。最后成功记录是 r3；早先 r2 的 600 秒超时不能作为最终失败或最终成功。当前 C1741 全新构建没有重新运行这项 FS 运行测试。

物理层另有 C1702 的 **21 条限定路径、52 用例 × 3、1,560 次类型化回调身份检查**；13 个物理入口没有因此获得运行验收，34 项不能整体宣称已验证，更不能等同于实物 NAND 控制器、电气时序、坏块和掉电保证。

物理操作表的 family 0/1 只是已恢复的两个族；它们不是经验证的 NAND/SD 或 A/B 盘枚举。只读 80B、2×10 槽的数据供应者见 [fs_physical_operations.c](../../firmware-rebuild/src/drivers/nand/fs_physical_operations.c)，不增加原入口计数。当前没有独立 SD 控制器/读写传输适配的选入证据。[fs_block_dispatch.c](../../firmware-rebuild/src/drivers/nand/fs_block_dispatch.c) 的原厂块入口明确忽略 `drive` 参数并调用 NAND 物理读写，不能因为 FAT 层有盘符就宣称 V600 B 盘已经支持。旧 alpha.28 的 SD/机型扩展成果和这条原厂 C 重建分支要分别验收。

### USB

协议/控制器 133 项包含 IRQ 前端、任务生命周期、EP0、描述符与标准/类请求、端点配置、Bulk/BOT、CBI、SCSI 命令/模式/状态及 GPIO/系统通知；再加 USB 应用和面板 7 项，共 **140 项 / 20 组**。`usb_cpu_boundaries.c` 的必要 CPU 边界单列在源码中，不能把普通业务代码或整段原机器码冒充必要边界。

已有历史 C1434 USB 窗口测试只覆盖分配失败和普通退出 2 个场景，没有实际执行 task3 和自然 USB 主机会话。该历史测试中的旧守卫 `2068582`，在 C1741 已由 `launcher_font_reload.c` 提供 C，不能继续写作“此入口尚未恢复”；但旧窗口测试也不能据此升级为 C1741 的整条 USB 会话验收。

本次冻结证据没有证明 Windows 实际枚举、反复退出/进入、H 盘读写、USB Debug 文件传输/触摸和供电唤醒在 C1741 的实物表现。旧 alpha 固件相关反馈不能替代这次重建分支验证。动态 USB 状态机、任务、块设备生产和外部主机行为仍需整链确认。

### 显示、触摸、背光、校准与电源

显示已包含普通 C 光栅/位图/传输实现；仍有明确普通旧代码依赖：[gui_display_transfer.c](../../firmware-rebuild/src/gui/gal/gui_display_transfer.c) 的 `MemToScreen` 在特定全局状态下调用低地址 **0x74** 的原例程。它不是仅凭“CPU 最小汇编”就能排除的普通显示算法依赖。C1741 统一链接/重定位证明不等于每个绘图入口都已自然运行或 LCD 时序已验收。

历史 Event28 有 68 条普通事件记录及 118 条 GUI 生命周期回归；RawEvent1 另有 29 条独立普通记录及全新构建合计 161 条记录，使用真正创建的 SDK ROS 任务、flag、时钟轮转和阻塞/唤醒/超时生产者。这些是软件事件域证据；ADC、手写板接触/松开/滑动、电气采样、真实 IRQ 嵌套与时间特性尚未验收。

校准已有数学/像素 C，Math2 的 126 条三方记录和全新统一构建可查。完整校准 UI 仍调用 **0x20092CA** 原厂普通后端；实际采样 **0x2008950**、事件服务 **0x200881E** 尚未选入 C1741。它们已有完整独立源稿，不能写成“没有 C”，也不能写成“已进入系统”。`settings_persistence.c` 的 6 项只证明原厂 28 字节设置记录，不是拔电池后触摸校准保持的新功能验收。

背光 2 项明确恢复原 9288S 的布尔开关行为；源码注释说明 **V600 三级控制未迁移**。LCD 亮度 4 项有历史 2,811 项限定测试（844 亮度、1,805 设置辅助、162 设置 GUI），不保证循环精确周期或实物电气行为。配置中的背光/亮度/自动关机等读写辅助不能代替电源状态机。

电源策略 **20678C8、20680B8**，关机前端 **200867C**，以及低地址自刷新/显示/关机链仍有原执行依赖。Power7 已存在完整 7 体、596 条原指令对应的 C 静态封稿；本次暂停前对 20680B8 的新调查没有形成新安装版本，也没有继续恢复。

### 关机 IRAM 和 NAND 加载的 RAM200：明确的未闭合项

Shutdown24 独立稿已恢复普通后缀和 24 个 C 函数，但没有安装进 C1741。实际组件为 **3,284B 普通 C + 342B 必要原子/NOP/PSR/SLP = 3,626B 代码**，另有 20B 真实数据；最少 **3,646B** 超过原搬移区 **3,396B**，真实严格链接器拒绝，溢出 **250B**。此数字还没有把缺失 CPU 入口和最终 ABI 当作已解决。另一个 low14 自刷新组件实际 102B，也比原 96B 槽大 6B。

关机切换存储器/时钟后，代码、callee、常量和返回链必须处在仍能取指/读写的区域。原流程会把 NAND 的 **512 × 10 = 5,120B** 搬到 **0x200..0x1600**，覆盖此前 **0x1400..0x1600** 的前段 IRAM；存活后缀不能随意放在这段，普通 C 也不能直接放外部模块后假定仍可执行。何时完成 ROM→IRAM 搬移、CPU 切栈/PSR/IRQ 入口及外层返回链，尚未通过最终链接和运行验收。

这里的 **RAM200 是 NAND 加载的普通代码，不是硬件 ROM**。固定 `nand-user.raw`（SHA256 `799b51c12192d1fabf56f0a856d20d488f0399dcce0095e3bbe635dc101498c0`）按原读周期的两种有据模式候选映射，各得到 5,120B 全 FF；目标代码输入缺失。其他 9288 参考机能提取到代码，不足以证明是 9288S / V600 同一目标，未替换。RAM200 普通 C、其活寄存器/栈/标志和是否返回仍 OPEN，不能猜作 `noreturn`。

### 音频与 Codec / 播放 worker

C1741 选入音频控制 7 项、音量 2 项、8 种 Codec 的 Close/Status 16 项，共 **25 项 / 3 组**。当前头文件已把私有消费者统一为 **有符号 `int codec_index`**，Status 形参为 `(int, void*)`、Close 为 `(int)`；不能继续把当前已选消费者写作“对象指针 ABI”。负 handle 仅原厂单边 `>9` 检查造成的越界域仍不纳入运行验收。

64 个私有向量目标的真实 writer 是 **2088B2E..2088F96（232 条）**。对冻结 profile 逐地址比对后：**16 个已选 C = Close8 + Status8；其余48个未选 C；writer 本身未选 C**。没有把未知表项含义按名字猜成已恢复能力。大多数 Open/Read/Write/播放/暂停、Codec 初始化、任务 worker 和分配/销毁生命周期仍依赖原厂代码。公共 Audio table 的已选显式类型项主要为 CloseAll / GetStatus / SetVolume；不能把 25 个入口说成音频栈已完成。

C1741 既有模型运行记录为 **102 用例 × 3 = 306**：16 个守卫入口覆盖，8 种 Status 成功分支覆盖；Close 成功域只覆盖 PCM、MIX 和 MP3 外部源。使用测试自有 handle/真实分配上下文，64B 拷贝走真正 memcpy 或 DMAcopy 的 <512B CPU 分支，不是硬件 DMA engine 的运行证明。没有伪造返回/PC，资源和租约恢复，但 AudioOpen、向量 writer、真实 worker 生命周期、真实压缩音频播放与硬件未验收。

Open408、Gate/DetectType、Close/Stop 及 PCM/MIX/ADP/WAV factories 已有完整独立 C 静态封稿，均未选入。它们的源码/词源/SDK 对象和 ABI 证据不能替代实际供应者整链。旧稿的私有 nominal 标签需与 C1741 新类型逐项对齐，不是直接拷入即可宣称闭合。

## 完整但未选入的独立封稿

“完整”仅指对应普通 C 源体已写全并封存，不代表供应者、动态 ABI、完整栈、IRAM 安装或运行/硬件验收。以下 10 组源码封包没有随本公共树发布，只有来源标识和 SHA，不提供不存在的相对链接。“已选”精确核对所列入口，不能按旧 `NOT_ACCEPTED` 名称推测当前是否已合入。

| 完整封稿 | 普通 C 体数 | 所列入口已选 C1741 | 未发布源码封包来源 | 限制 |
|---|---:|---:|---|---|
| AudioOpen408 | 1 | 0 | `AudioOpen1-static-NOT_ACCEPTED-0a5710c23c1a`；SHA256 `0a5710c23c1aa0a92a4c69563808f3e1e7fce7255e5096de0333b80e8068e1ad` | 完整普通入口 C；私有向量和 worker 生命周期未闭合 |
| Audio Gate27 / DetectType105 | 2 | 0 | `AudioOpenSuppliers2-static-NOT_ACCEPTED-57708ec30bb9`；SHA256 `57708ec30bb977c60c8b62a32d8f12d608ccf6bd5a346b871ba1a978d10f1be0` | 完整普通 C；Gate 的电源供应者仍未选入 |
| Audio Close121 / Stop48 | 2 | 0 | `AudioCloseStop2-static-NOT_ACCEPTED-299cfe914db9`；SHA256 `299cfe914db9fac1b8a6cff81ceb330d356aeb3b5fd38f8a371e3e535aef58c0` | 完整普通 C；旧稿私有回调标注不可直接视作 C1741 最新签名 |
| PCM Open117 | 1 | 0 | `AudioPCMOpen1-static-NOT_ACCEPTED-7bcca5352807`；SHA256 `7bcca535280798eee1911d7317225edb1b429338e97734a3dd85856490a85377` | 完整静态 C；未统一链接、未执行播放 |
| MIX Open135 | 1 | 0 | `AudioMIXOpen1-static-NOT_ACCEPTED-a28e1a1164e5`；SHA256 `a28e1a1164e5d170e5efbc40a866a4b7a00bab798bb1d9ed82dda07f19ea5174` | 完整静态 C；未统一链接、未执行播放 |
| ADP Open207 | 1 | 0 | `AudioADPOpen1-static-NOT_ACCEPTED-b4ec0e61abc7`；SHA256 `b4ec0e61abc71dca47230feb272e58300c33b4d4d38ece30b5bb8df3f7f126c1` | 完整静态 C；保留原失败路径行为，未播放验收 |
| WAV Open426 | 1 | 0 | `AudioWAVOpen1-static-NOT_ACCEPTED-174194253366`；SHA256 `174194253366e8dccde01624d29a599cb37eb66001171b8594d289675f9080e6` | 完整静态 C；实际机器 own-frame124B vs原72B，未完整调用栈验收 |
| GUI Event Power7 | 7 | 0 | `GUIEventPower7-static-draft-NOT_ACCEPTED-4c1d5c33f01c`；SHA256 `4c1d5c33f01c84bae8febb081618c028aeea192b104c44e48a7c8520fc73576b` | 已有完整7体596条源稿；不是刚开始写20680B8 |
| Calibration Sampler3 | 3 | 0 | `CalibrationSampler3-static-draft-NOT_ACCEPTED-1676748ef184`；SHA256 `1676748ef1840fce22a0e85f3c5cad44b6d9d2da5b74f8062991187841a58fd2` | 完整普通采样/事件/自刷新 C，low14预算超6B；未安装 |
| Shutdown24 | 24 | 0 | `Shutdown24-unified-C-static-NOT_ACCEPTED-35be0a5d23ad`；SHA256 `35be0a5d23adcb4b8f07407429f756d93af2e007b3feda8dfe24a6ef254fc399` | 普通后缀已恢复；IRAM布局被真实链接器拒绝，最终CPU入口未闭合 |

Power7 的 7 个普通 C 体已经存在，其中 `20678C8` / `20680B8` 等当前系统依然通过 import 执行原厂代码；“已有完整源稿”和“已进入统一构建”是两个状态。未继续恢复或覆盖其封稿。

CodecCloseStatus16 的旧静态包名称仍带 `NOT_ACCEPTED`，其 16 个入口已由后续 C1741 合入，另有306项限定运行证据，不能列成“未合入16项”。CoreBackends5 只闭合 Exit/loop/Boot 3 项普通供应链；Review/Calibration 仍依赖电源/采样，关机 `200867C` 普通前端未恢复，不能把5项全算闭合。CoreBackends5 未发布源码封包来源 `CoreBackends5-source-NOT_ACCEPTED`，SHA256 `33add2d981f165c174f3a06e5d353b6fe667a6f70053845bd38c186677dae26f`。

## 已有验证摘要和未发布历史记录

下面 SHA 标识原记录，不表示原始日志或封包已随仓库发布。公共 JSON 链接是去本机路径的摘要；历史版本的限定结果不会自动升级为 C1741 同场景重跑。

| 记录 | 公共摘要 / 来源标识 | 实际范围 |
|---|---|---|
| c1741_fresh | [C1741_FROZEN_FRESH.json](../validation/C1741_FROZEN_FRESH.json)；来源 `C1741-frozen-sourceZIP-fresh-verification`；原记录 SHA256 `954a571587f192f5164b06e493a24445a85eeaabb08ba9dc1334b55011b5b3e7` | 8 gates; 806 exact products; 358 C objects/layout; 1276 unchanged sources; two typed indirect calls; no new FS/Status/Codec runtime in this run |
| c1741_linked | 来源 `C1741-system-C-build-validation`；原记录 SHA256 `a84d7ff28b1ca42f89124288e7f57e34c4542c533f6de2ed4dbe654889deb609` | 1741 linked entries; original implementations retained; unresolved dynamic references exist; whole_system_C_complete=false |
| fs1716_runtime | [C1716_FS_SCOPED_HISTORY.json](../validation/C1716_FS_SCOPED_HISTORY.json)；来源 `C1716-PhysicalMMIO-fs-r3-validation`；原记录 SHA256 `93a1af0ad5826aa857dff0ed95a36533998c019a730df71e5011cc6fb62c6787` | factory/main/moved true RAM NAND format, mount and scoped FS operations; 100 progress callbacks/role; synthetic NAND; not silicon; not all34 physical paths |
| fs1716_retained | 来源 `C1716-FRESH-FS-RETENTION-r3`；原记录 SHA256 `aa33edcb492e57946f1c2623f107c117833ebe6cd64b739bc850cab24fce54b2` | retains final r3 evidence; C1741 fresh does not rerun this runtime |
| physical1702_runtime | 来源 `C1702-PhysicalMMIO52x3-RETAINED-r3`；原记录 SHA256 `d20e3c760c8766bb1fc814a4f22b69c4d780881afe8b8521ddcc9deb790d55ab` | 21 scoped physical entry paths; 52 cases x3;1560 typed callback identity checks;13 remaining physical entries not runtime-accepted; no silicon |
| codec1741_runtime | [C1741_CODEC_SCOPED_RUNTIME.json](../validation/C1741_CODEC_SCOPED_RUNTIME.json)；来源 `C1741-PhysicalMMIO-codec-r2-validation`；原记录 SHA256 `03e13cf3f1290f64635822701b6d982c82483cd1773b27ca8eb8e63c27c0b63e` | 102 cases x3=306; guards16; Status positive all8; Close positive PCM/MIX/MP3 external source only; test-owned handles and contexts; no actual Open/vector writer/worker lifecycle; no silicon |
| usb1434_historical | 来源 `C1434-USB-audio-DELIVERY`；原记录 SHA256 `2ec8eb9f2d03c392d6c0be1dbaf02cf6bcc6b569f018ef191c61dd8ed984995b` | scoped audio161 cases; USB window allocation-failure/normal-exit2 cases; task3/host USB session not executed; old guard2068582 now selected C, so not a current missing-provider claim |
| gui_event28_historical | 来源 `GUIEvent28-DELIVERY`；原记录 SHA256 `6b630db970093e49ff73bacea444d759d82748939d0313df3433b059f35a073f` | 68 ordinary event cases plus118 GUI lifecycle regressions, SDK positive19/negative6; no physical ADC or touch acceptance |
| raw_event1388_historical | 来源 `C1388-RawEvent-IRQv2-DELIVERY`；原记录 SHA256 `35a38d91251ef68f58e137eb901888685eaaa5b62d1e5587bfd48ccd5efbd0a8` | 29 unique ordinary records; fresh combined161 incl prior regressions; true SDK ROS block/wake/timeout producers; ADC/touch/IRQ sampling not accepted |
| brightness1426_historical | 来源 `C1426-Brightness4-DELIVERY-r2`；原记录 SHA256 `d4e3962461887d4e87662c272754b0818c449d97f9438ac96aefb2295b54ce1a` | 2811 total scoped cases=844 brightness+1805 settings support+162 settings GUI; repeated fresh; physical electrical/cycle timing false |
| calibration1509_historical | 来源 `C1509-Unified-Math2-DELIVERY`；原记录 SHA256 `8f2289819d2b0a39c992eddb8bebcbb7558a26db3d078cf07e02c329d602530d` | 126 three-way Math2 records; unified source fresh build; not full sampling/calibration GUI or hardware |
| power7_static | 来源 `GUIEventPower7-DELIVERY`；原记录 SHA256 `47b16470f36da3075ea3a403340f4162df84e80cf8718e91d80a2b1b00e40985` | 7 complete ordinary C bodies,596 original instructions, static only; not selected1741 |
| sampler3_static | 来源 `CalibrationSampler3-DELIVERY`；原记录 SHA256 `6415c88ccda2071d3197b0d618080f5d138c69f180253cd3b16a98a8e7fac2bb` | 3 bodies/265 original instructions; private/SDK pairs exact; low14 C102B exceeds original96B by6; not installed |
| shutdown24_static | 来源 `Shutdown24-DELIVERY`；原记录 SHA256 `1ffa961a2cad0debf6606813401a89510696da3b6c35ee7f64f4f6fac720d85e` | 24 ordinary C bodies, component3626B+20B data=minimum3646B vs3396B original; strict link rejected250B overflow; CPU entry/handoff still OPEN |
| ram200_missing_input | 来源 `RAM200-input-audit-DELIVERY`；原记录 SHA256 `a1cf69868e85ab4d8664f7d33a29ccefcc53d7ac3bc782cfaf4d8b14ed072688` | two read-cycle-based candidates each5120B all FF in fixed target NAND; no target RAM200 code identity or ABI acceptance |
| c1741_unified_build | [C1741_UNIFIED_BUILD.json](../validation/C1741_UNIFIED_BUILD.json)；来源 `C1741-unified-build`；原记录 SHA256 `84b497a2e43a9cf13a1f599e0b73e922e9a77b9c66cc726a42572e8cde6d50cb` | main/moved and typed/own-stack/metadata/ROS/fixed-table gates; not full-system runtime or hardware acceptance |

## 已选源码与恢复说明

以下括号是该源文件已选原入口数，单字节 getter 与大状态机同样各算一个入口，不能用它估算系统百分比。模块范围之间按照本报告的分组统计；本报告未覆盖全部窗口控件、字体、文本、ROS 或内置应用。

### 逻辑文件系统 / 格式化 / 块与 DMA 支持

[fs_paths_init.c](../../firmware-rebuild/src/filesystem/files/fs_paths_init.c)（3）, [fs_paths.c](../../firmware-rebuild/src/filesystem/files/fs_paths.c)（11）, [fs_stream_openclose.c](../../firmware-rebuild/src/filesystem/files/fs_stream_openclose.c)（5）, [fs_stream_read.c](../../firmware-rebuild/src/filesystem/files/fs_stream_read.c)（3）, [fs_stream_write.c](../../firmware-rebuild/src/filesystem/files/fs_stream_write.c)（3）, [fs_attributes.c](../../firmware-rebuild/src/filesystem/files/fs_attributes.c)（12）, [fs_directory_mutation.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_mutation.c)（3）, [fs_directory_mutation_api.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_mutation_api.c)（4）, [fs_directory_rename.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_rename.c)（1）, [fs_directory_delete.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_delete.c)（4）, [fs_find_first.c](../../firmware-rebuild/src/filesystem/files/fs_find_first.c)（3）, [fs_directory_iteration.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_iteration.c)（5）, [fs_volume_queries.c](../../firmware-rebuild/src/filesystem/fat/fs_volume_queries.c)（2）, [fs_find_directory.c](../../firmware-rebuild/src/filesystem/files/fs_find_directory.c)（1）, [fs_component_names.c](../../firmware-rebuild/src/filesystem/files/fs_component_names.c)（6）, [fs_directory_create.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_create.c)（8）, [fs_match_component.c](../../firmware-rebuild/src/filesystem/files/fs_match_component.c)（1）, [fs_directory_entries.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_entries.c)（3）, [fs_lfn_writer.c](../../firmware-rebuild/src/filesystem/fat/fs_lfn_writer.c)（1）, [fs_directory_cache.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_cache.c)（3）, [fs_directory_lfn.c](../../firmware-rebuild/src/filesystem/fat/fs_directory_lfn.c)（2）, [fs_cache_writeback.c](../../firmware-rebuild/src/filesystem/fat/fs_cache_writeback.c)（13）, [fs_volume_mount.c](../../firmware-rebuild/src/filesystem/fat/fs_volume_mount.c)（7）, [fs_volume_format.c](../../firmware-rebuild/src/filesystem/fat/fs_volume_format.c)（1）, [fs_position_read.c](../../firmware-rebuild/src/filesystem/files/fs_position_read.c)（2）, [fs_fat_mutation.c](../../firmware-rebuild/src/filesystem/fat/fs_fat_mutation.c)（3）, [fs_fat_next.c](../../firmware-rebuild/src/filesystem/fat/fs_fat_next.c)（1）, [fs_name_match.c](../../firmware-rebuild/src/filesystem/files/fs_name_match.c)（2）, [fs_name_codec.c](../../firmware-rebuild/src/filesystem/files/fs_name_codec.c)（10）, [fs_device_format.c](../../firmware-rebuild/src/drivers/nand/fs_device_format.c)（1）, [fs_block_dispatch.c](../../firmware-rebuild/src/drivers/nand/fs_block_dispatch.c)（2）, [fs_dma_copy.c](../../firmware-rebuild/src/drivers/nand/fs_dma_copy.c)（1）。

### 物理 NAND / ECC / 映射与分配

[fs_ecc_parity.c](../../firmware-rebuild/src/drivers/nand/fs_ecc_parity.c)（4）, [fs_physical_init.c](../../firmware-rebuild/src/drivers/nand/fs_physical_init.c)（1）, [fs_physical_map_scan.c](../../firmware-rebuild/src/drivers/nand/fs_physical_map_scan.c)（1）, [fs_physical_allocator.c](../../firmware-rebuild/src/drivers/nand/fs_physical_allocator.c)（2）, [fs_physical_sector_read.c](../../firmware-rebuild/src/drivers/nand/fs_physical_sector_read.c)（1）, [fs_physical_write.c](../../firmware-rebuild/src/drivers/nand/fs_physical_write.c)（1）, [fs_nand_read.c](../../firmware-rebuild/src/drivers/nand/fs_nand_read.c)（6）, [fs_nand_checks.c](../../firmware-rebuild/src/drivers/nand/fs_nand_checks.c)（10）, [fs_nand_write.c](../../firmware-rebuild/src/drivers/nand/fs_nand_write.c)（8）。

### USB 控制器 / EP0 / BOT / CBI / SCSI

[usb_system_notifications.c](../../firmware-rebuild/src/drivers/usb/usb_system_notifications.c)（2）, [usb_scsi_status.c](../../firmware-rebuild/src/drivers/usb/usb_scsi_status.c)（17）, [usb_task_lifecycle.c](../../firmware-rebuild/src/drivers/usb/usb_task_lifecycle.c)（9）, [usb_irq_frontend.c](../../firmware-rebuild/src/drivers/usb/usb_irq_frontend.c)（9）, [usb_controller_lifecycle.c](../../firmware-rebuild/src/drivers/usb/usb_controller_lifecycle.c)（13）, [usb_bulk_endpoints.c](../../firmware-rebuild/src/drivers/usb/usb_bulk_endpoints.c)（7）, [usb_gpio_status.c](../../firmware-rebuild/src/drivers/usb/usb_gpio_status.c)（8）, [usb_cpu_boundaries.c](../../firmware-rebuild/src/drivers/usb/usb_cpu_boundaries.c)（3）, [usb_ep0.c](../../firmware-rebuild/src/drivers/usb/usb_ep0.c)（11）, [usb_bot_transport.c](../../firmware-rebuild/src/drivers/usb/usb_bot_transport.c)（9）, [usb_protocol.c](../../firmware-rebuild/src/drivers/usb/usb_protocol.c)（2）, [usb_cbi_status.c](../../firmware-rebuild/src/drivers/usb/usb_cbi_status.c)（3）, [usb_standard_requests.c](../../firmware-rebuild/src/drivers/usb/usb_standard_requests.c)（14）, [usb_class_requests.c](../../firmware-rebuild/src/drivers/usb/usb_class_requests.c)（4）, [usb_endpoint_configuration.c](../../firmware-rebuild/src/drivers/usb/usb_endpoint_configuration.c)（1）, [usb_cbi_sense.c](../../firmware-rebuild/src/drivers/usb/usb_cbi_sense.c)（4）, [usb_scsi_commands.c](../../firmware-rebuild/src/drivers/usb/usb_scsi_commands.c)（13）, [usb_scsi_modes.c](../../firmware-rebuild/src/drivers/usb/usb_scsi_modes.c)（4）。

### 原厂 USB 应用和连接面板

[launcher_usb_panel.c](../../firmware-rebuild/src/apps/usb/launcher_usb_panel.c)（6）, [stock_usb_application.c](../../firmware-rebuild/src/apps/usb/stock_usb_application.c)（1）。

### 帧缓冲 / GAL / GDI / 位图 / 屏幕传输

[gui_gc_lifecycle.c](../../firmware-rebuild/src/gui/graphics/gui_gc_lifecycle.c)（13）, [gui_hw_copy.c](../../firmware-rebuild/src/gui/gal/gui_hw_copy.c)（1）, [gui_raster_pixel.c](../../firmware-rebuild/src/gui/gal/gui_raster_pixel.c)（10）, [gui_fb2_remaining.c](../../firmware-rebuild/src/gui/gal/gui_fb2_remaining.c)（10）, [gui_bitblt_pixels.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_pixels.c)（6）, [gui_packed_rows.c](../../firmware-rebuild/src/gui/gal/gui_packed_rows.c)（6）, [gui_packed_operations.c](../../firmware-rebuild/src/gui/gal/gui_packed_operations.c)（3）, [gui_display_transfer.c](../../firmware-rebuild/src/gui/gal/gui_display_transfer.c)（1）, [gui_bitmap_gal.c](../../firmware-rebuild/src/gui/images/gui_bitmap_gal.c)（7）, [gui_gal_color.c](../../firmware-rebuild/src/gui/gal/gui_gal_color.c)（5）, [gui_gdi_outlines.c](../../firmware-rebuild/src/gui/graphics/gui_gdi_outlines.c)（4）, [gui_gal_properties.c](../../firmware-rebuild/src/gui/gal/gui_gal_properties.c)（3）, [gui_gal_transfer.c](../../firmware-rebuild/src/gui/gal/gui_gal_transfer.c)（9）, [gui_gc_palette.c](../../firmware-rebuild/src/gui/graphics/gui_gc_palette.c)（1）, [gui_gal_drawing.c](../../firmware-rebuild/src/gui/gal/gui_gal_drawing.c)（5）, [gui_bitblt_gal.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_gal.c)（2）, [gui_gc_clipping.c](../../firmware-rebuild/src/gui/graphics/gui_gc_clipping.c)（3）, [gui_gc_lines.c](../../firmware-rebuild/src/gui/graphics/gui_gc_lines.c)（4）, [gui_fillbox.c](../../firmware-rebuild/src/gui/gal/gui_fillbox.c)（1）, [gui_bitmap_fill.c](../../firmware-rebuild/src/gui/images/gui_bitmap_fill.c)（1）, [gui_bitmap_part.c](../../firmware-rebuild/src/gui/images/gui_bitmap_part.c)（2）, [gui_saved_box.c](../../firmware-rebuild/src/gui/gal/gui_saved_box.c)（2）, [gui_bitblt_window.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_window.c)（2）, [gui_bitmap_expand.c](../../firmware-rebuild/src/gui/images/gui_bitmap_expand.c)（6）, [gui_gdi_pixel.c](../../firmware-rebuild/src/gui/graphics/gui_gdi_pixel.c)（5）, [gui_image_area.c](../../firmware-rebuild/src/gui/images/gui_image_area.c)（2）, [gui_icon_draw.c](../../firmware-rebuild/src/gui/images/gui_icon_draw.c)（1）, [gui_bitmap_compile.c](../../firmware-rebuild/src/gui/images/gui_bitmap_compile.c)（2）, [gui_rectangles.c](../../firmware-rebuild/src/gui/graphics/gui_rectangles.c)（16）, [gui_screen_save.c](../../firmware-rebuild/src/gui/gal/gui_screen_save.c)（1）, [gui_screen_restore.c](../../firmware-rebuild/src/gui/gal/gui_screen_restore.c)（2）, [gui_rect_reverse.c](../../firmware-rebuild/src/gui/graphics/gui_rect_reverse.c)（1）, [gui_bitmap_memory.c](../../firmware-rebuild/src/gui/images/gui_bitmap_memory.c)（5）, [gui_image_format.c](../../firmware-rebuild/src/gui/images/gui_image_format.c)（1）, [gui_system_screen_stack.c](../../firmware-rebuild/src/gui/gal/gui_system_screen_stack.c)（4）。

### 按键 / 触摸坐标 / 事件采集与队列

[gui_event_input.c](../../firmware-rebuild/src/gui/events/gui_event_input.c)（14）, [gui_lifecycle_input.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_input.c)（10）, [gui_event_hardware.c](../../firmware-rebuild/src/gui/events/gui_event_hardware.c)（7）, [gui_event_queue.c](../../firmware-rebuild/src/gui/events/gui_event_queue.c)（7）, [keyboard_override.c](../../firmware-rebuild/src/drivers/input/keyboard_override.c)（1）, [gui_key_translate.c](../../firmware-rebuild/src/gui/events/gui_key_translate.c)（2）, [gui_raw_event.c](../../firmware-rebuild/src/gui/events/gui_raw_event.c)（1）。

### 输入 IRQ70 入口

[input_irq70.c](../../firmware-rebuild/src/drivers/input/input_irq70.c)（1）。

### 手写采集 / 归一化 / 特征与识别

[pen_model.c](../../firmware-rebuild/src/services/handwriting/pen_model.c)（7）, [pen_capture.c](../../firmware-rebuild/src/services/handwriting/pen_capture.c)（5）, [pen_normalizer.c](../../firmware-rebuild/src/services/handwriting/pen_normalizer.c)（1）, [pen_math.c](../../firmware-rebuild/src/services/handwriting/pen_math.c)（3）, [pen_features.c](../../firmware-rebuild/src/services/handwriting/pen_features.c)（1）, [pen_evaluator.c](../../firmware-rebuild/src/services/handwriting/pen_evaluator.c)（1）。

### 触摸校准数学与像素辅助

[input_calibration_pixels.c](../../firmware-rebuild/src/services/calibration/input_calibration_pixels.c)（5）, [input_calibration_math.c](../../firmware-rebuild/src/services/calibration/input_calibration_math.c)（1）。

### 9288S 背光开关和 LCD 亮度串行输出

[lcd_brightness.c](../../firmware-rebuild/src/drivers/display/lcd_brightness.c)（4）, [backlight.c](../../firmware-rebuild/src/drivers/display/backlight.c)（2）。

### 电源状态图形 / 闹钟状态辅助

[gui_power_status.c](../../firmware-rebuild/src/services/power/gui_power_status.c)（2）。

### RTC / 日历 / 闹钟文件及选择辅助

[rtc_counters.c](../../firmware-rebuild/src/drivers/rtc/rtc_counters.c)（6）, [rtc_calendar.c](../../firmware-rebuild/src/drivers/rtc/rtc_calendar.c)（5）, [rtc_datetime.c](../../firmware-rebuild/src/drivers/rtc/rtc_datetime.c)（4）, [alarm_calendar.c](../../firmware-rebuild/src/services/power/alarm_calendar.c)（3）, [alarm_file_service.c](../../firmware-rebuild/src/services/power/alarm_file_service.c)（6）, [alarm_select.c](../../firmware-rebuild/src/services/power/alarm_select.c)（1）。

### 原厂设置记录持久化

[settings_persistence.c](../../firmware-rebuild/src/apps/settings/settings_persistence.c)（6）。

### 音频控制 / 音量 / Codec Close 与 Status

[audio_control.c](../../firmware-rebuild/src/audio/engine/audio_control.c)（7）, [audio_volume.c](../../firmware-rebuild/src/audio/engine/audio_volume.c)（2）, [codec_close_status.c](../../firmware-rebuild/src/audio/codecs/codec_close_status.c)（16）。

已发布的原恢复说明（它们各自描述当时版本和限定边界，当前是否选入以冻结 profile 为准）：

[C_RECOVERY.md](../../firmware-rebuild/C_RECOVERY.md), [FS_DMA_COPY_RECOVERY.md](../../firmware-rebuild/FS_DMA_COPY_RECOVERY.md), [STOCK_USB_AUDIO_RECOVERY.md](../../firmware-rebuild/STOCK_USB_AUDIO_RECOVERY.md), [BITMAP_DRAWING_RECOVERY.md](../../firmware-rebuild/BITMAP_DRAWING_RECOVERY.md), [GAL_REMAINING_RECOVERY.md](../../firmware-rebuild/GAL_REMAINING_RECOVERY.md), [GUI_EVENT_RECOVERY.md](../../firmware-rebuild/GUI_EVENT_RECOVERY.md), [RAW_EVENT_RECOVERY.md](../../firmware-rebuild/RAW_EVENT_RECOVERY.md), [INPUT_IRQ70_RECOVERY.md](../../firmware-rebuild/INPUT_IRQ70_RECOVERY.md), [CALIBRATION_MATH_RECOVERY.md](../../firmware-rebuild/CALIBRATION_MATH_RECOVERY.md), [CALIBRATION_PIXEL_RECOVERY.md](../../firmware-rebuild/CALIBRATION_PIXEL_RECOVERY.md)

## 机型与交付边界

BBK 9288S 的此 C1741 镜像没有本次真机验收，BBK V600 也没有同版本的三级背光、SD/B盘、USB、电源与音频真机验收。alpha.28 的新增功能、机型适配和历史真机反馈与原厂 C 恢复分开记录，不作为 C1741 的验收。

当前可发布的是已恢复且选入的维护性源码、构建和审计工具及明确范围的验证摘要；它仍是混合恢复工作稿。关机 IRAM 超预算、目标 RAM200 输入缺失、普通供应者与动态生命周期等 OPEN 项保持原样。
