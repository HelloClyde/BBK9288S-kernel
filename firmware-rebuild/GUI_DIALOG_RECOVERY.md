# 对话框与模态循环恢复

本批新增 `src/gui/dialog/gui_dialog.c`、`src/gui/dialog/gui_dialog_ops.c` 和 `src/gui/dialog/native_gui_dialog.h`，合计十个原生入口。它们是参与统一链接的 C 实现，不在旧入口新增跳板；原厂保留体及未解析动态调用仍存在，全系统恢复尚未完成。

| 原入口 | C 入口 | 行为 |
| --- | --- | --- |
| `02029726` | DestroyAllControls | 保存 next 后逐个销毁子控件，不因拒绝返回而中止 |
| `02029744` | CreateMainWindowIndirect | 建立主窗口、逐个创建模板控件，失败时按原顺序回收 |
| `02029860` | DestroyMainWindowIndirect | 控件、主窗口、待处理消息、最终释放的原厂次序 |
| `02029888` | DialogBoxIndirectParam | 父窗口禁用／恢复、初始化／焦点、模态循环、idle 回调及退出清理 |
| `02029A1E` | EndDialog | 写回模态结果槽并投递退出状态 |
| `02029EC8` | GetNextDlgTabItem | 正向／反向遍历可见、启用且有 Tab 标记的控件，包含回绕 |
| `0202FEDC` | GetWindowElementColor | 37 项窗口配色，越界索引返回零 |
| `0202FF06` | IsMainWindow | 原厂 tag／kind 校验 |
| `02030B52` | EnableWindow | 主窗口同步桌面状态、随后通知窗口；控件异步通知 |
| `02030D24` | GetWindowAdditionalData | 校验窗口并返回附加数据 |

模板布局和 ABI 已与本机固定 SDK 的 `gui/guiWindow.h`、`RT_table/RT_GUI.h` 及原厂访问交叉核实。主窗口参数 52 字节，menu 在 12、icon 在 16；对话框模板 48 字节，icon 在 28、menu 在 32、控件表在 40、additional_data 在 44；控件记录 40 字节，控件对象 previous_sibling 在 212。结构有 C33 编译期断言。SDK 的 MainWindowCleanup 和 DestroyAllControls 均为 void，测试比较其副作用和保存寄存器／栈，不把偶然 R4 残值算作规定返回值。

原厂边界约定保留：空控件表指针使构造失败，负／零控件数不进入创建循环；尺寸计算按 32 位回绕；构造失败与正常销毁的消息作废次序不同；模态初始化后模板的 additional_data 仍留着结果槽栈地址；结束对话框在队列缺失时仍返回成功；无子控件时 Tab 查询返回传入的 current。兼容基线没有顺手修正这些行为。

`tools/test_gui_dialog.py` 在原厂、统一链接 C 和异址 C 上进行 697 组对照，检查返回值、完整对象内存、窗口调用事件、保存寄存器和 SP。覆盖模板逐项映射与 11 参数控件调用、主窗口／子控件构造失败、销毁拒绝、正反 Tab 遍历、模态消息／字符分派、父窗口恢复及即时绘制状态。对照中的构造／释放、ShowWindow、SetFocus 和模态 GetMessage 供给为明确夹具；通知队列、Tab 遍历、EnableWindow、EndDialog、TranslateMessage 和 DispatchMessage 实际执行。

整机隔离 NAND 另运行真实 GUI：测试用 C 回调委托系统 DefaultDialogProc 创建原生 button，经 C 模态循环发送并消费 idle、扫描码和关闭消息；扫描码实际翻译为 `a`，EndDialog 返回 7，退出后父窗口样式、活动窗口、控件链和即时绘制状态恢复。最新批次的 DefaultDialogProc、ShowWindow 和 SetFocus 也已恢复为 C，并增加 Esc、关闭及方向键的完整运行检查，见[焦点恢复](GUI_FOCUS_RECOVERY.md)。分配器、默认对话框过程、控件回调、桌面和消息传递均没有替代夹具。测试回调仅临时加载到 QEMU `027C0000`，不进入固件，也不计作恢复入口；源码、编译后哈希及地址单独归档。

首轮整机探针把主窗口宿主误当作控件 owner 读取，导致测试断言失败；生产源码未因此改动。修正测试字段后，独立 NAND 复测通过，首次错误说明保留。该记录不是冷启动故障证据。

真实堆／区域／绘图后端、桌面过程、控件主过程和 ROS 等待仍依赖原实现。所有结果来自固定 QEMU，没有刷写真机，不能推导真实 USB、SD 或扩大 KNL 的引导兼容性。
