# 核对 C33 程序的调用栈

请使用同一次编译生成的 ELF、KNL、重定位报告和指令表。先按照独立构建说明生成两套布局。下面的命令在 firmware-rebuild 目录运行，$layout 取 system-linked 或 system-moved，$independent 指向离线构建的输出目录。ELF 旁边还需要保留同名的 .relocations.json。

    python -B tools/linked_stack.py --elf "$independent/$layout/output.elf" --kernel "$independent/$layout/guest-only.knl" --opcodes "build/$layout/native/opcode-map.json.gz" --out "$layout-stack.json"

报告用函数地址区分同名局部函数。peak 表示从进入函数时的栈指针向下计算的同步调用上限，不计调用者已压入的返回地址。函数里的 CALL 计入 4 字节返回地址，尾跳转不另加。通过 deepest_edge 可以跟踪取得该上限的调用链。ROS 调度切换到其他栈时停止计算当前栈。

peak 为 null 表示尚未证明。blockers 标出本函数的动态调用、外部模块、CPU 边界或未处理的内存覆盖。blocked_by 指向未闭合的被调函数，递归环也保留。界面消息可以进入不同的程序回调，不能把空值按零相加。此检查不含异步中断嵌套、BDA 自身栈和真实设备的最坏情况。

账户服务沿用外部对象。工具核对两个 C 调用点及其链接目标，未检查外部实现的内部逻辑或栈用量。

## 语音片内代码的条件栈上界

运行 `tools/speech_stack.py` 时，传入和 `linked_stack.py` 相同的四个参数，
输出到单独的 JSON 文件。仅在语音区已经装载且相关调用期间未被电源管理
代码覆盖的条件下，才可使用 `additional_bounds` 中的字节数。工具按实际
机器指令核对每个调用点的栈占用和返回地址，单独检查跨段的语音调用。
共享地址本身无法证明语音区已装载，或证明中断与任务切换安全。

## NAND 初始化后的同步调用

在 firmware-rebuild 目录运行以下命令，另一个布局可把 system-linked 改为 system-moved。输出文件须为新文件。

```
python -B tools/fs_stack.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out fs-linked.json
```

分析先校验完整 ELF、镜像、操作表及配置，然后沿 8 个调用者的机器指令追踪寄存器与栈槽。两条路径合流时只保留完全一致的值。分支延迟槽按实际执行顺序处理。报告按 NAND 的两个操作族分别计算，再取两者的保守合并。若绑定、指令或调用形态变化，先复核差异。

只有在操作表已按所选芯片正确安装、调用路径所需的可选 copy_back 槽存在、且调用符合编译器 ABI 时，方可使用 additional_bounds 中的结果。这里不覆盖运行中的换表、嵌套中断、外部调用或介质实测。格式化有 3 处调用依赖应用提供的进度函数，这些位置保留为空，不会生成对应函数的完整栈上界。原始 linked_stack 报告保留。

### 格式化进度回调

fs_stack.py 的 format_dispatch 将开机任务、格式化窗口与外部 FS 第 23 槽分开。两个内置调用点通过重定位表及编译后的参数寄存器核对。live_to_callback 只计算从指定调用者进入进度函数时已占的同步栈空间，未计入进度函数自身、后续调用和嵌套中断。外部 BDA 可以传入自己的回调，无法用两个内置地址代替。标签指针的旧式特殊值 1 会禁用进度回调。该工具只读构建文件。

在 firmware-rebuild 目录执行以下命令，使用配置的原厂输入和 QEMU 复测两个内置进度函数。请在两套布局构建完成后使用新的输出目录。

```
python tools/format_progress_check.py --out build/progress-check
```

该检查对原厂和两套布局各执行 115 例。开机回调使用实际数字格式化函数。窗口回调覆盖进度值 0 到 100、负数和有符号整数边界。测试检查返回值、调用约定、坐标、显示文本与重绘消息顺序，到达绘图及消息分发入口即记录参数并模拟返回。此过程不执行磁盘格式化，不挂载介质，也不证明界面渲染或完整调用链的栈上界。

## USB 任务的同步栈

用 tools/usb_stack.py 代替上文的 tools/linked_stack.py，仍按同一布局传入 ELF、内核、指令表和新的输出路径。
工具核对 USB 状态分派的两个只读槽、表基址和 HALT 后重新取值的分支，再从 USB 任务追到物理读写的回调。
报告中的 family0 和 family1 分别表示固定使用对应的 NAND 操作表。either 对每次操作取两者较大值。
deepest 给出最深调用链。峰值从任务函数入口计，不含异步中断和任务切换到其他栈后的用量。

这些结果要求物理操作表已正确安装，所用操作可用，且 USB 在取表时读到的状态为 0 或 1。
若 HALT 返回后读到的状态仍然无效，原厂也会越过表的范围，此路径没有栈上界结论。

## 桌面事件从入口到回调的栈用量

在 firmware-rebuild 下运行以下命令。每次使用新的输出路径，ELF、KNL 和指令表取自同一次构建。

~~~
python tools/desktop_hook_stack.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out build/desktop-hooks.json
~~~

工具检查 SDK 函数槽、两个钩子表的地址和长度、鼠标选择字节的初始值、直接调用及间接调用所在的指令。
入口为窗口句柄为 0 的 SendMessage，调用者的返回地址已经入栈。从这里到目标回调入口，逐层计入每个函数自己的最大栈帧和 4 字节调用返回地址。
当预处理与菜单放行，且输入通过相应的筛选时，当前键盘和鼠标两条路径的计算值都是 88 字节。
五个键盘槽按顺序调用，彼此的栈用量不累加。鼠标事件至多调用一个选中的钩子。
键盘按下时，同时满足 (lp & 12) 与 (lp & 0x30) 的组合键先进入 CheckQuit，跳过钩子。
从三个公开注册或注销入口起算，到达对应桌面处理函数时为 40 字节。

报告另列三个内置鼠标回调自身的栈帧。应用也可以注册回调。报告不限制这些外部入口，
也不涵盖回调继续调用的函数、嵌套消息、异步中断、任务切换或无效槽位。它无法给出整个 GUI 任务的栈上界。

## 工具列表至时间设置、资源管理的栈用量

以下命令使用同一份构建中的 ELF、KNL 和指令表，报告需指定新文件名。

~~~
python tools/launcher_app_stack.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out build/launcher-apps.json
~~~

工具核对开机初始化的分类 9、六条工具记录的范围和两个入口的标题、属性及目标。每条记录占 344 字节，内置入口在 +4。
时间设置的下标为 3，资源管理为 2。选择时将一条记录复制到待启动区，随后桌面处理消息 0x7f6。
这两轮消息的栈分开计算。发送消息时的调用栈不会一直保留到应用运行。
应用启动时，窗口描述符的 +24 字段写入回调地址，主窗口在发送第一条 0x61 消息前将其复制到窗口对象的 +116 字段。

从桌面的 DispatchMessage 入口到内置应用入口，两条路径都需要 168 字节。
从各自的应用入口算起，创建窗口、运行消息循环和退出清理是不同的阶段，下列各项不累加。

| 目标入口 | 时间设置 | 资源管理 |
|---|---:|---:|
| 创建主窗口时的 0x61 回调 | 172 B | 92 B |
| GetMessage 或 MainWindowCleanup | 140 B | 104 B |
| 消息循环分派到本窗口的回调 | 148 B | 112 B |

时间设置窗口收到退出键后，到 ProcessKey 入口为 248 字节。每一层取自身最大帧并计入 CALL 压入的 4 字节返回地址，
终点不含目标函数自身的栈帧。检查仅针对表项未改写且窗口创建成功的两条路径，不覆盖外部程序、嵌套消息、中断或其他任务，
不能作为整个任务的栈上界。
