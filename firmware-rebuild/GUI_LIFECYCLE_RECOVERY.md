# 窗口与消息队列生命周期恢复

本批 C 源码为 `src/gui/window/gui_main_window.c`、`src/gui/events/gui_queue_lifecycle.c`，结构定义为 `src/gui/core/native_gui_lifecycle.h`、`src/gui/events/native_gui_queue.h`。只恢复已核实的字段含义，未核实字段仍保留不透明名称。

| 原入口 | C 入口 | 已恢复行为 |
| --- | --- | --- |
| `020374F6` | internal_InitQueue | 默认容量 16、分配 28 字节消息环、初始化索引与 16 槽定时器；保留分配失败时未初始化的字段 |
| `02037578` | internal_CleanupQueue | 按 next 链释放通知节点，释放消息环并清空 ring 指针；保留原厂未清通知头／尾和其他字段的行为 |
| `020375AE` | internal_CheckedMainWindow | 校验 tag／主窗口 kind；保留 0 输入返回 FFFFFFFF 的原厂约定 |
| `02037E48` | ThrowAwayMessages | 将通知链和未消费环形槽中属于目标窗口或其控件的窗口号改为 FFFFFFFF，返回作废数，不压缩队列 |
| `0203074C` | CreateMainWindow | 分配 256 字节主窗口，裁剪输入边界，建立字段和滚动条状态，复制标题，顺序投递创建消息并处理失败清理 |
| `02030988` | DestroyMainWindow | 请求关闭托管窗口；任一回调拒绝则停止；成功时从桌面移除、释放辅助块／私有 DC 并作废待处理消息 |
| `020306F2` | MainWindowCleanup | 释放标题、菜单／系统菜单与区域，释放主窗口内存，按原厂顺序清空清理后全局状态 |

主窗口创建参数的实际 ABI 为 52 字节：style、exstyle、caption、menu、icon、host、callback、left/top/right/bottom、background、additional_data。menu／icon 顺序已与固定 SDK 及实际赋值交叉核实。分配的主窗口是 256 字节；已核实的队列指针位于 220，宿主位于 208，托管链头／后继位于 212／216。布局均有 C33 编译期大小和偏移断言。MainWindowCleanup 在 SDK 中为 void；其清理副作用和寄存器约定均比较，R4 的偶然残值不作为 API 返回值。

系统菜单依赖已正名：`0202AD78..0202AEA8` 是 `CreateSystemMenu(HWND, UWORD style)`，`0202B238..0202B286` 是 `DestroyMenu(HMENU)`，两者 SDK 返回值都是 32 位有符号 `T_WORD`（HMENU 同样是 T_WORD），不能将其称为 DC 创建／释放。窗口偏移 48 为菜单、52 为图标、56 为系统菜单。原厂 `020307CE` 将参数 style 捕获至 R7，`020307D0` 写入窗口；接下来的 exstyle／menu／icon 处理不重新装载 R7。`020307EC..02030804` 用该捕获值判断 `WS_CAPTION|WS_SYSMENU`，并以 R6=window、R7=捕获 style 调用系统菜单。C 保留同一捕获点和两项参数，避免字段重叠时重读已改变的 style。

创建过程的消息顺序保留为 `61 → 25 → 22 → 26 → 桌面 F0 → 60`。其中 26 由仍为原生实现的客户区更新辅助函数发出。61 或 60 回调返回非零会走原厂失败路径；60 拒绝后还会向桌面发送 F1 撤销登记。销毁和最终释放是两个入口，不能在 DestroyMainWindow 中提前释放对象而改变 BDA 调用约定。

原厂边界行为没有顺便改写：calloc 失败返回 FFFFFFFF；right/bottom 大于等于屏幕尺寸时改写调用者参数；消息作废只改窗口字段；队列清理不重置所有元数据。无效的主窗口参数可能和原厂一样导致越界访问，恢复基线没有加入改变行为的校验。

`tools/test_gui_lifecycle.py` 实际运行原厂、统一链接 C、异址 C 三份实现。覆盖：

- 队列容量默认值、极值和分配失败；池块／堆块混合通知链的清理。
- 满／空和跨末端的环形队列、直接窗口与所属控件的消息作废。
- 主窗口样式、双滚动条、私有 DC、宿主、标题长度和边界裁剪。
- 两次创建回调拒绝、分配失败、清理私有 DC、托管窗口拒绝关闭和最终资源释放。
- 系统菜单创建夹具逐项记录真实 R6／R7，不再只记录窗口参数。最小化／最大化按钮及两种窗口状态共 16 种组合，与 caption／system-menu 四种门控和两种 exstyle 交叉覆盖；另用 16 个参数／输出重叠夹具验证捕获 style 在后续字段写入后仍用于菜单判断及调用。

夹具替代分配器、菜单／区域清理、系统菜单／私有 DC 创建和窗口回调体；原生字符串函数、客户区辅助函数、队列解析、通知池释放与消息作废链实际执行。重叠参数用 calloc 夹具在清零后恢复输入，只用于验证原厂字段访问次序。客户区回调参数中的栈地址按其矩形内容比较，避免把正常 C 栈帧差异当作行为差异。结果同时比较返回值、保存寄存器／栈、完整测试对象字节和调用事件；系统菜单本体尚未恢复，本批参数验证不冒充菜单后端已执行。

系统菜单 ABI 修正的旧版证据保存在 `build/analysis/gui-next-timers/menu-abi-fix/old/evidence/`。`create-30000000-0-none` 中原厂以 `[027A0800,30000000]` 调用，旧版 C 两种链接地址均误传 `[027A0800,00000001]`。旧源码、profile、两个 C 模块、首个差异及失败收据均独立保留。修正版私有 profile 只重命名同址 imports；源码不改变菜单实现或其他功能。

修正版完整 lifecycle 微对照 **504 组三路全部通过**，其中 64 组核对系统菜单的两个调用参数，包含 16 组捕获 style 的字段重叠。修正版收据为 `build/analysis/gui-next-timers/menu-abi-fix/fixed/evidence/menu-ABI-fix-validation.json`，逐例摘要为同目录 `cases.json.gz`。此修正的专门运行未打开 NAND、GUI、USB 或执行全量套件；其余整机验证仍由统一构建流程负责。

整机另使用隔离 NAND 打开并关闭资源管理、系统设置和时间窗口，检查控件类与 ROS，并回归 USB class/BOT/SCSI。首个设置用例停留在校准首点，未到桌面，独立复测通过；失败截图和日志保留。没有据此声明冷启动稳定性。

后续批次已恢复主要堆分配及 ROS 信号量／队列算法；标题池、DC／区域资源后端、客户区辅助函数、桌面主过程、控件主过程与其余 ROS 等待／中断逻辑仍为原生依赖；调度器三条入口已在后续批次恢复。这些依赖在配置中明确绑定，仍需要后续恢复。旧函数体与未解析动态引用尚保留，本批不代表 GUI 或全系统 C 恢复完成，也未刷写真机。
