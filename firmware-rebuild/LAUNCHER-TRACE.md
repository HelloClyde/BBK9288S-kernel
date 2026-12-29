# 工具列表的栈回溯

这个检查器读入已经录制的调试轨迹，逐层核对栈中保存的返回地址。它不启动模拟器，也不会按轨迹中的路径打开文件。
生成轨迹需要带 C33 断点的调试环境和一个独立的空白易失盘。原机介质不参与测试。

## 重放

在 firmware-rebuild 目录执行。把 TRACE 换成对应镜像的完整 JSON 记录。每次输出到一个新文件。

~~~
python tools/launcher_return_words.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --trace TRACE --out build/return-words.json
~~~

检查原厂内核时，用 --factory 替代 --elf 和 ELF 路径，--kernel 指向 profile 确定的原厂 KNL。
第二种编址使用 system-moved 的 ELF、KNL 和对应指令表。检查精简镜像时使用其实际 ELF、KNL 和同布局的指令表。
检查器核对文件摘要、指令、调用点和轨迹中的栈内容。摘要可以发现选错的输入，不能单凭一份轨迹认定设备的身份。

## 采集契约

从复位进入桌面，选择工具分类，先打开时间设置，按退出键返回，再打开资源管理并退出。每次仅启动这两项。
事件由触摸或键盘产生。使用调试断点和只读内存采样，不代写消息、窗口句柄或任务状态。

完整 JSON 包含 role、image、elf 和 events。image、elf 分别是 KNL、ELF 的 SHA-256 小写十六进制串。
原厂使用 role 为 factory，elf 为 null。其他角色须提供 ELF 摘要。events 按发生次序记录。
检查器使用 stage 为 breakpoint 且 symbol 非空的项。symbol 取去掉 native_ 前缀的函数名。
每项还含十六进制串 pc、sp、first，整数数组 args 保存 R6 到 R9，reason 为 GDB 的 T05 停止应答。
first 是 SP 处的小端 32 位字。code_words 是以相对 SP 的十进制字节偏移为键、十六进制字串为值的对象。
按 4 字节对齐读取至本任务栈上界。保留全部候选代码地址，校验器只取依据调用层次计算出的槽位。

1. 在 launcher_select_category 停下，核对参数为桌面窗口、分类 9、索引 0。
2. 每个应用顺序记录 launcher_enqueue、launcher_select_entry、gui_PostMessage 和 home_proc。
   GUI 可能先分派其他消息。每次遇到 0x7f6 之前的消息，解除入口断点，在入口加 2 字节记录 home_after_push，
   让 pushn 实际执行后再监听入口。否则调试器会反复命中同一个 PC。
3. 在 home_proc 的间接 CALL 之前记录 app_call。十六进制串 target 和 owner 分别是调用目标和桌面句柄。
   当前 C 镜像从 R0、R6 取值，原厂带延迟槽，从 R4、R3 取值。CALL 和返回断点由对应 ELF 或原厂 profile 定位。
4. 记录 time_settings 或 resource_manager 入口及 gui_CreateMainWindow。后者还需把 R6 所指创建参数的 +24 字段保存为十六进制串 procedure。
   随后记录 time_WindowProc 或 resource_window_proc 收到第一条 0x61 消息和 gui_GetMessage。
5. 时间设置退出时额外记录 time_ProcessKey。两项均需记录 gui_MainWindowCleanup、app_resume、
   launcher_visibility、gui_GetMessage。app_resume 的断点在应用 CALL 的返回 PC，原厂要越过延迟槽。

## 结果范围

每条返回链从暂停位置的 SP 起算。检查器解码 CALL 和延迟槽，把实际返回字和预期下一条指令地址比较，
再加 4 字节和调用者自身的栈帧，继续核对上一层。对 app_call 和 app_resume 则先跨过仍在使用的桌面窗口过程栈帧。
两个入口的栈帧可不同，窗口创建、消息循环和清理阶段也分别核算。
当前参考镜像每轮原厂检查 72 个返回地址，重编译镜像检查 74 个。资源管理多出两个来自独立消息循环函数的返回地址。
此结果仅说明这些采样点吻合，不覆盖更深的嵌套、其他应用、中断或任务栈的最坏情况。

