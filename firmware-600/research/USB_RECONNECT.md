# USB 菜单重新进入：alpha.3

用户反馈发生在听说王 600 真机运行统一内核时：第一次连接可用，按机内退出后再次进入，只停在“退出键退出”，没有进入实际 USB 连接状态，电脑也不识别；重启后恢复。

## 已确认的代码缺口

原厂 USB 菜单 `02042946` 调用 `020838be`，重新初始化控制器；启动阶段也调用这个入口。alpha.2 只在 `020841ac` 断开回调清理新增 B 盘状态，未覆盖菜单初始化。原厂 `02085992` 重置 BOT/SCSI 原始全局变量，也未同步新增的双 LUN 状态。因此重新初始化后可能仍有旧的 `usb_lun`、sense、弹出或禁止弹出状态。

以 alpha.2 二进制（SHA-256 `331482fa0ac0c3fe51c9032790d2607ea5c216b89cf793b5a6708c70e09b7e56`）执行新增的 `test_usb_candidate_qemu.py`：完成 B 盘操作及弹出后，执行真实菜单调用 `02042946..0204294c`，断言 `new USB session retained old LUN` 失败。此处只证明状态清理缺口，不是完整复现用户的物理 USB 连接故障。

## 补丁

- 挂钩 `020838be`。已识别的 600 分支在仍占用 B 时先调用原厂断开函数，随后结束 B 占用、检查布局、刷新缓存，清除会话状态，最后执行原厂 USB 初始化。启动时没有 B 占用，不探测 SD。
- 挂钩 `02085992`。原厂 BOT 初始化完成后清空双 LUN sense/attention 缓存并回到 LUN 0；普通 BOT 重置保留 B 主机占用、dirty、弹出及禁止弹出状态，避免把传输重置当作安全弹出。
- 断开时也清除旧的双 LUN sense；未知机型的这些入口继续调用原厂逻辑，不修改桥接会话状态。
- 保留 `media_lost` 和布局变化的重启锁定，不借重新进入 USB 清掉数据保护。

## 验证范围

176 条 USB 组件操作，包括首次弹出后的菜单重入、连续三轮带写入/错误/禁止弹出的菜单重入、重新读出主机数据，以及 BOT 重置时保留 dirty/ownership。52 条统一镜像操作包含未知机型 USB 初始化与原厂 9288S 的状态对照。15 项静态/单元检查核对全部重定向；端点 DMA 代码保持原字节。

实际菜单入口、原厂控制/BOT 初始化及新增 C33 代码执行于 QEMU。FIFO 硬件初始化 `02083a5e` 被替换，SD/NAND 扇区和 ROS 信号量为夹具；未运行真实 USB 主机握手、并发时序或物理 SD。因此 alpha.3 是针对已确认缺口的测试修正，真机重连问题是否完全解决仍待复测。

两原厂断开函数 `9288S:020841ac` / `600:020911ca` 的寄存器操作一致。时钟复位差异不是本次已确认的故障原因，补丁未添加猜测性的时钟或引脚写入。

## alpha.6：实际磁盘窗口未经过前述入口

后续真机反馈仍是首次成功，再次进入停在“9288S 等待连接”。复查发现，上述组件测试的 `02042946` 是另一个初始化/提示函数，实际内置功能 `02043408` **不调用它**：在 `0204341A` 调用存储就绪检查 `02067F9A`，通过后 `0204344A` 直接恢复 task3，随后创建磁盘窗口。窗口退出消息 `02043360` 路径暂停 task3；不会自动执行原生 USB detach/init。不能把原任务暂停视为控制器已断开。

以 alpha.5 二进制（SHA-256 `9b3c00e370c46e0aa647e4e832d7f0e6bfff0dfcf5db00eac42b1afa9ffd5dde`）从真正入口执行至任务恢复，预置上一轮 `02308C08=1`、`02308C50=1`：两种机型各十轮均保留 `(1,1)`；新回归断言在第一轮即失败。这里只确认初始化缺口，未复现 Windows USB 电气握手。

alpha.6 在 `0204341A` 的**单个延迟调用**接入 `usb_disk_ready`，保留其 R1 延迟赋值及原存储就绪检查。通过后在 GUI 普通任务中调用 `usb_platform_prepare_disk`：复用受保护的原任务/USB IRQ 所有权、原生 detach/init 和 SRAM 检查，保持 D+ 软件断开经过已验证的 64 原生计时单位（下界超过 250ms），再恢复原 USB IRQ/任务暂停状态，保持 USB 时钟开启并退出 snooze，由原窗口恢复 task3。Debug 停止路径仍恢复原时钟状态；键盘向量、IRQ、待处理事件均保持。准备失败返回 false，走原窗口错误/提前退出，禁止继续恢复不确定状态下的任务。B 的缓存/布局检查仍由原桥接清理，布局保护锁不清除。

127 项模型检查通过，新增生产磁盘准备的十轮保持插线、受控断开、任务/IRQ 恢复、失败拒绝检查。`test_disk_reconnect_qemu.py` 新增 26 个真实磁盘入口组件场景：两种机型各十轮，恢复任务前状态变为 `(0,0)`；两机型分别覆盖原存储检查失败、错误任务上下文、控制器准备失败。该组件将控制器所有权/计时边界替换为执行真实 detach/init 的 C33 跳板；FIFO、ROS 锁/恢复及存储就绪使用夹具。生产所有权与计时顺序另由主机模型验证。端点主机握手、DMA 和真机连续重连仍待复测。

## alpha.7：首次选择磁盘出现 -404

用户确认 alpha.6 重启后第一次选择普通磁盘模式即显示 `Debug error: FFFFFE6C`。该值是 `E_STOP=-404`，可由切换前 owner 非 IDLE、文件清理进度失败、停止超时等路径产生，旧错误处理丢失真实原因。独立 NAND/600 引导夹具冷启动读取 `debug_state=0, owner=0, owner_error=0`，未复现该次真机首次报错，不能将其归因于已确认的某个物理控制器错误。

alpha.6 将磁盘路径复用为 CDC claim/restore，加入了普通 MSC 不需要的 SRAM 快照和持久 owner 状态；其 C33 磁盘回归又在此处使用跳板，未覆盖这条生产路径。alpha.7 移除此依赖，恢复原有 Debug 所有权代码，新增 `usb_disk_prepare` 直接执行原生 task3 暂停、USB IRQ 屏蔽、detach/init、已验证的软件断开间隔和暂停/IRQ 状态恢复。保持真实 Debug 所有权拒绝保护；磁盘准备失败不设置 CDC FAULT，原驱动保持暂停并可在下次初始化重试。

磁盘入口测试不再以跳板替换准备代码，直接运行生产 C33 路径和原生 MSC/BOT 初始化；FIFO、ROS 锁/暂停/恢复、时间推进及存储就绪仍为夹具。28 个场景覆盖两机型各十轮、ready/已暂停任务、USB IRQ 原使能状态、原生连接状态清零、存储/上下文/延时失败和失败后重试；每轮 CDC owner 保持零。85 个 Debug C33 操作新增冷启动首次磁盘委派、owner 故障原始错误、文件清理错误、磁盘准备错误和仅一次正确标题提示。原生 GUI/ROS 验证额外先选择一次普通磁盘，Debug 尚未启动；不再替换 owner getter，最终磁盘窗口为返回零夹具。

报错窗口按选择区分 `USB Disk`/`USB Debug`，原样保留底层错误并显示 D/U 状态，供下一次真机定位。真实 USB 主机首次枚举、重连以及用户报告错误是否消失尚未验证。

## alpha.8：暂停之下仍有原生事件等待

用户确认 alpha.7 错误提示已消失，但再次进入磁盘仍等待连接，拔插线也一样。原 task3 的 `02083316`、`02083434`、`02084456` 使用 `wai_flg(2,0x1111,OR)`；窗口退出用 `sus_tsk(3)` 叠加暂停。原 `rsm_tsk(3)` 只清 TCB 状态中的暂停位，不能移出事件等待队列。alpha.7 的组件测试把恢复调用作替身，没有验证这一点。

`test_disk_task_runtime_qemu.py` 在独立 NAND 完整启动后，从实际 GUI 任务调用原 ROS API。先让真实 task3 执行无插线分支并阻塞在事件组 2，随后调用原暂停 API（状态 7 → 15），运行生产磁盘准备并调用原恢复。alpha.7（SHA-256 `06ff1c6069e401e7b311e623dff89799e2f3bc1ca160049bf88280074c9056c4`）三轮准备后均保持 15，恢复后为 7，VBUS 检测计数不再增加；原 `set_flg(2,1)` 后才重新检测。预置旧恢复标志 `023918D8=1` 时需额外一次唤醒，确认其会再次进入恢复等待。报告 `evidence/disk-task-alpha7-baseline.json`。

alpha.8 在 task3/USB IRQ 暂停期间、原生初始化及软件断开等待完成后，清零旧恢复标志，使用原 `set_flg(2,1)` 发布唤醒，再按原暂停状态交回窗口。新磁盘会话启用原 USB IRQ bit6，与原 USB_Init 的设置一致，不再恢复旧会话可能关闭的使能位。不会直接编辑等待队列、保存栈或任务 PC，也不修改键盘 IRQ。事件发布失败拒绝恢复任务并保留原错误。

两机型各三轮原生 ROS 验证：准备后状态 15 → 11（解除等待，仍暂停），恢复后再次调用 VBUS 检测，再以未插线状态正常等待事件；不需额外人工唤醒。仅替换 VBUS 检测为返回未插线并计数、USB FIFO 设置为返回零，原任务、事件组、调度、暂停/恢复、GUI、时钟均未替换。新报告为 `evidence/disk-task-native-validation.json` 和 `evidence/disk-task-600-validation.json`。组件入口 30 场景另覆盖旧 IRQ 关闭位、恢复标志和事件失败拒绝。仍未验证真实主机握手、端点 DMA 或物理重连。

## alpha.9：真机仍停在原总线挂起循环

用户确认 alpha.8 仍失败，但 Debug 可连接。本机通过实验 VID/PID 1209:9288 和严格协议身份读取 RAM：image_id=30474F1D，usb_disk_prepares=2，usb_disk_error=0，task3 状态 15，保存 SP=0229221C，其 SP+36=0208445A。切换 Debug 已重置控制器和原 USB 全局变量，因此不能把当前寄存器状态当作失败瞬间；task3 栈未重建，其返回位置仍提供了原生总线挂起等待证据。整理记录见 evidence/disk-alpha8-physical-readonly.json，不包含 NAND 或用户文件。

原函数 020842D4 在 02084456 等待事件组 2，唤醒后清事件并跳回 020842F8。原初始化清掉软件状态后，单独 set_flg(2,1) 不会让它退出：必须在 02308C14 bit7 触发实际 VBUS 重读，或收到其他有效状态。alpha.8 的原生 ROS 回归只覆盖 02083434 的未插线等待，未覆盖此嵌套循环。

扩展回归通过原 task3 的 020835FA 控制分支进入 020842D4，确认真实保存栈返回 0208445A。alpha.8 三轮均在准备/恢复后继续停留，补原 VBUS 状态再唤醒才退出到外层 02083438。报告 evidence/disk-suspend-alpha8-baseline.json。没有修改任务 PC、保存栈或等待队列。

alpha.9 在原生初始化后、USB IRQ 和任务仍暂停时，置 RAM 状态 02308C14 bit7，再发布原事件。旧挂起循环读取实际 VBUS：有线时返回到外层重新连接，无线时走原断开路径后回到外层等待。它不是硬件中断的 W1C 寄存器，也不强制 VBUS 为真。两分支各七场景通过：三轮无插线、三轮旧总线挂起后拔线、一轮保持插线并确认到达新原生连接入口。末项连接入口只计数并结束，FIFO 和受控 VBUS 为夹具，其余任务/ROS/GUI/时钟为原生。

新增 usb_disk_trace：版本/计数加四条 32 字记录，在准备前、准备后、磁盘窗口退出、Debug claim 前捕获。每条含任务状态、保存 SP、时钟/USB IRQ、原生连接和恢复状态、邮箱、64 字节保存栈。短 CPU 锁内只读硬件状态与 RAM，不读端点、不写 NAND；CDC 初始化不会清掉记录。tools/capture_usb_state.py 验证相同 image_id 后只读导出，便于下一轮真机失败定位。真实电脑重新枚举、端点 DMA 仍须真机确认，9288S 真机尚未提供。

## alpha.9 真机后续：PC 设备描述符请求失败

用户确认普通磁盘模式中机端显示连接成功，PC 报错，机端不能退出切到 Debug。PC 端确认原 Debug 所在根集线器 Port5 出现 USB\VID_0000&PID_0002，ProblemCode=43、HardwareIds=USB\DEVICE_DESCRIPTOR_FAILURE。只读查询该根集线器端口的 IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX（Windows SDK packed 35 字节）返回 DeviceFailedEnumeration=2、FullSpeed=1、Configuration=0、DeviceAddress=0、OpenPipes=0、缓存设备描述符全零。全零只说明未取得有效描述符，不能声称设备确实发送了全零数据。不存在可用的 USB 磁盘或 Debug CDC 接口。

代码对照：原 task3 的 02083518 在检测到线路 J 状态后就发送连接消息；GUI 的 MSG0831 设置 0238086C=1 并显示“连接成功”，早于主机完整描述符/配置流程。原退出键 KEYUP0012 wParam=1 在 0204332A..0204332E 因该标志非零而被拒绝。因此本次不能把机端文字当作电脑枚举成功证据。

PC 端针对这一个失败实例执行 pnputil /restart-device 被 Windows 拒绝访问，未成功重新枚举。临时 USBHUB3 ETW 会话已经停止；本次没有取得新的枚举事件，不据此推断具体 URB 错误。记录见 evidence/disk-alpha9-pc-failure.json；原始只读信息保存在本机 build/physical-alpha9-pc，不包含 NAND/用户文件。

后续代码审计候选：原 native init 结束时写 MISC=27 关闭时钟，原 attach 写 17 同时启动时钟和退出 snooze。此前磁盘断开延时发生在时钟关闭期间，不是时钟启动稳定时间。Epson S1C33L05 手册 VI-2-24 要求 USBCLKEN 启动到清 USBSNZ 严格超过 250ms。Debug wake_usb 已处理此顺序，MSC 尚未复用。此处是待修补和验证的时序缺口，不能仅凭 PC 代码43确认就是本次物理根因。控制端点/描述符 SRAM 状态同样尚无真机快照。

参考：Epson https://global.epson.com/products_and_drivers/semicon/pdf/id000276.pdf 第565页（零基）；Microsoft USB_NODE_CONNECTION_INFORMATION_EX https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbioctl/ns-usbioctl-_usb_node_connection_information_ex 。

## alpha.10：补齐 MSC 时钟启动间隔

新增 usb_platform_disk_clock，仅允许 owner=IDLE、固定原生配置、task3 已暂停、USB IRQ 已屏蔽且 BCU/等待位有效。通过原受保护写 helper 置 MISC clock+snooze，始终调用完整已验证延时，再复核 clock/snooze、BCU，退出 snooze 并检查 USB revision。即使上次等待中断后 clock 已开启，重试仍完整等待。不 claim CDC、不保存/写回 SRAM，不改 USB FIFO 或键盘 IRQ。该 helper 在 usb_disk_prepare 的 native detach/init 前后各调用一次，避免 FIFO/描述符在刚开时钟时初始化，以及 init 结束后重连直接从27跳到17。

三个主机模型验证等待期间 snooze/解锁、首次 USB 读取在等待后、保持 CDC IDLE/暂停/IRQ、排他保护与中断后重试。磁盘入口36场景明确验证两个时钟阶段分处原初始化两侧，两阶段失败都不恢复驱动，后续重试允许成功。完整 QEMU 原生 ROS 回归将此硬件 guard 替换为返回零，因其 BCU 模型不完整；真实时钟序列由生产代码主机模型检查，而非削弱固件 guard。当前 PC 状态不能确认该时序缺口是代码43的唯一原因，真实 USB 请求仍须复测。

## alpha.10 真实 ETW 与 alpha.11 对照

用户确认 alpha.10 第一次即无法识别。开始临时 USBHUB3 记录后，用户确认拔线重插，得到321条事件：根口5开始枚举，事件160四次报告 Device Descriptor Failed，UsbdStatus=C0000011（本机 SDK usb.h 映射 USBD_STATUS_XACT_ERROR），NtStatus=C0000001；重试3次后事件63达到上限，64枚举失败。记录已停止。标准描述符额外查询在设备已被标记失败后返回 WinError433（不存在设备），不能据此取得新的目标返回数据。摘要见 evidence/disk-alpha10-live-enumeration.json；原 ETL/XML 仅在本机 build/physical-alpha10-replug。

600 原厂 USB 初始化 020908DC/02090A7C、9288S 020838BE/02083A5E 的主要寄存器序列一致，尚未确认此处的机型差异。现有 QEMU 测试替换了 FIFO 初始化，不能证明真实描述符传输正确。

alpha.11 是对照/诊断变更：冷启动原 task3 尚处于11、没有连接状态、Debug未启动且为首次磁盘选择时，保留原启动控制器状态，走原恢复入口，不做额外重初始化。暖重入逻辑保留，以避免同时引入多处猜测。窗口创建处挂钩原 WndProc 指针，在原计时/连接/关闭事件捕获被动 USB/EP0/SETUP 状态；原48字节保存栈保留 SP+36 的等待返回位置。MISC17且USB revision12时才读取这些寄存器；不读会递增地址的FIFO或描述符DATA，不写地址/Join或确认IRQ。

窗口退出键只在硬件VBUS为低时清除0238086C过早连接GUI标志，再调用原WndProc的暂停/关闭流程。物理插线时仍保护退出。过早的“连接成功”固定字串改为同长度“线路接入”，避免称主机已枚举。生产C33组件核对了冷启动不碰控制器、指针重定向、拔线退出保护和硬件快照字段。此版本仍需真机对照，不把未验证的首连效果写作完成修复。

四条环形记录之外，另留一条最后插线快照；USB仍有VBUS时的窗口初始化、原生计时消息0144、连接通知或退出键会更新该槽，拔线/关闭/Debug切换不覆盖。失败时可先在线按一次退出键保存当时状态，再拔线退出。快照只读寄存器，不清状态或改变数据通路。

## alpha.11 真机首连成功

用户反馈已连接且文案变成“9288S线路接入”。本机PC确认 VID04B8/PID0507 大容量存储设备正常，LUN0 BBKDI CT 与LUN1 TSW600 SD Card均枚举为OK。根口5描述符为1201000200000040B8040705000101020301，Configuration=1、Address=16、OpenPipes=2、ConnectionStatus=DeviceConnected；额外标准设备描述符请求成功返回18字节。H盘“听说王600”为Healthy FAT，只读读取 H:\系统\kernel.bin 得到alpha.11对应SHA256 9d6591040e8d4425770e292dc0957ac5818810e2ba9b4f34d707e3e4925f996c。未写机内文件。

这次首连可以成立，不再仅凭机端文案判断。SD接口虽然已枚举，容量仍为空，不等于SD介质可用。保留原启动配置恢复了本次首连；具体哪一项晚期重初始化破坏了控制器尚未确认。第二次进入、Debug切换、介质写入和9288S实机仍须分别确认。摘要见 evidence/disk-alpha11-first-physical.json。

## alpha.11 真机第二次连接通过

在首连通过后，开始临时 USBHUB3 记录，请用户安全弹出、拔线、机上退出、重进普通磁盘并插线，不重启；用户反馈再次出现H盘。PC再次确认同一 VID04B8/PID0507 和两LUN均无Problem，描述符18字节有效，Configuration=1、Address=17（首连16）、OpenPipes=2。H盘Healthy FAT；再次只读kernel.bin SHA256与alpha.11一致。

本轮655条ETW事件包含根口5枚举开始和成功完成（事件61、NtStatus0），没有描述符失败160、重试62、上限63或枚举失败64/197。记录已停止。摘要见 evidence/disk-alpha11-reentry-physical.json。这次“首连→安全弹出/拔线/机内退出→重入”的真机复现通过，无需改刷新的固件；仍不推广为所有切换路径、长时间重入、B介质写入或9288S实机的验收。
