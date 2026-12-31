# GUI 消息分派与队列恢复记录

源码为 `src/gui/events/gui_dispatch.c`、`src/gui/events/gui_get_message.c` 和 `src/gui/core/gui_block_pool.c`，布局前缀为 `src/gui/events/native_gui_queue.h` 与 `src/gui/core/native_gui_objects.h`。这些是部分已核实结构，不能用作完整窗口／队列的分配大小。

| 入口 | 原地址 | 已恢复语义 |
| --- | --- | --- |
| MainWindow 内部解析 | `020375CA` | 0 返回 FFFFFFFF；无效 tag 返回 0；kind 11 返回自身，其余返回 B8 的 owner，一跳解析 |
| MessageQueue 内部解析 | `020375F2` | 0 返回桌面队列；其余通过主窗口 DC 字段取得队列 |
| HavePendingMessage | `020376B8` | 检查通知头、环形队列读写位置和 A200FFFF 状态掩码 |
| BroadcastMessage | `02037704` | 栈请求的第 1–3 项传递原消息参数，通过桌面 166 消息广播 |
| PeekPostMessage | `02037EE0` | 有队列时先清空 28 字节输出；筛选采用有符号比较；remove 仅为 1 时取出；保留原状态标记行为 |
| PostMessage | `02037F76` | 缺少队列返回 -1；满返回 -2；绘制 B1 仅置标记；普通消息写 28 字节槽的前 16 字节 |
| PostQuitMessage | `02038006` | 缺队列返回 -1；否则置退出标记并返回 0 |
| SendMessage | `02038024` | FFFFFFFF 原样返回；0 使用桌面过程；其余直接使用窗口回调；保留原厂没有空回调检查的行为 |
| SendNotifyMessage | `02038042` | 通过原生块分配器取得节点，设置消息并接入尾链；保留分配失败返回 0 的行为 |
| DispatchMessage | `020380BA` | 分派 28 字节消息的前 4 字段；空回调返回 0；无效窗口返回 FFFFFFFF |
| GetMessage | `02037720` | 按原厂优先级处理退出、通知、普通消息、绘制、时钟和 16 个定时器槽；等待回调返回后继续取消息 |
| FindPaintWindow 内部遍历 | `0203760A` | 优先查当前窗口的无效区域，再深度优先查子窗口和同级窗口 |
| block_alloc | `0203350C` | 惰性分配块池，从当前游标搜索空块，耗尽后回退到单块堆分配；不在同一次扫描中回绕 |
| block_free | `020335C2` | 标记 1 释放堆块；标记 2 清空池块并向前回收游标；保留原厂未使用返回值的寄存器行为 |

队列前缀字段为 flags(0)、通知头(4)、通知尾(8)、等待回调(12)、ring(16)、capacity(20)、read(24)、write(28)、16 项定时器窗口(32)、16 项定时器 ID(96)。通知节点 next 在 28，其他消息字段位于 0–12。标记包括 paint `02000000`、notify `10000000`、时钟 `20000000`、ring `40000000`、quit `80000000`，低 16 位为定时器待处理位。恢复时保留原厂的检查、顺序和没有加锁的路径，没有把加固或线程改造混入对照基线。

内部队列解析在无效非零窗口上可能读取物理 DC 地址；实现用显式整数地址访问表达原厂行为，避免通过 C 空结构对象的未定义解引用来描述硬件地址。环形队列索引计算仍依赖原生有符号余数函数 `02098FD2`；通知分配与释放现由本批 C 内存池实现，池内部依赖原生 calloc `020972DA`、free `02097514` 和有符号除法 `02098FB4`。GetMessage 的 OS 等待回调与 MemToScreen `02007124` 仍需后续恢复。

GetMessage 保留的细节包括：只在首次进入时清空 28 字节输出，等待后不再次清空；出队通知后不清尾指针；空的环形队列分支清标记；绘制栈索引按有符号字节解释；可见且覆盖全屏的窗口会停止下层扫描；绘制队列排空后才调用刷屏。优先级测试覆盖 64 种标记组合、通知存在／不存在和三种窗口归属。

`test_gui_dispatch.py` 是原厂、链接 C、异址 C 三方执行夹具，实际运行上述实现，只截获回调体和通知块分配。它比较完整窗口／队列／节点／环形槽的前后字节和返回值，覆盖正常与失败路径。Broadcast 的 C 编译器可能内联零窗口 SendMessage，所以封装对照允许在等价桌面接收边界核对四参数和返回值，避免把内联误判为行为差异。

`test_gui_consumer.py` 实际执行消费者与内存池的 775 组测试，只截获 calloc/free、OS 等待和 LCD 刷屏边界，原生算术辅助函数实际执行。测试比较输出、内存池、队列、绘制栈、全局变量及边界事件。16 个定时器槽分别验证，避免只测试低位；曾发现槽 9 的掩码被固定后端优化为错误的变量 RL，现用 volatile 只读表保持字加载／AND，独立探针记录当前工具链／QEMU 组合的差异。

完整入口对照使用 `test_system_c.py`，连同[主窗口](GUI_LIFECYCLE_RECOVERY.md)、[控件](GUI_CONTROL_RECOVERY.md)、[默认分派／字符翻译](GUI_DEFAULT_KEYS_RECOVERY.md)和[对话框](GUI_DIALOG_RECOVERY.md)，当前共 109 个入口、17,858 组均通过。快速诊断可以使用：

```powershell
python firmware-rebuild/tools/test_system_c.py --dispatch-only --only-function native_gui_PeekPostMessage --out firmware-rebuild/build/peek-debug
```

选择性运行只写 `selected-dispatch-validation.json`，不能作为全入口验收；完整验收仍要求所有已恢复 C 入口有对照，且源码、头文件、配置和镜像在测试期间不变。验收收据绑定这些哈希，清单发现输入变化时会撤销已验证状态。

本批整机回归另执行真实桌面、原生按钮生命周期、编辑框字符输入、设置、时间、资源管理及 ROS／FAT16 路径；API 测试停在 C GetMessage 入口。主窗口、控件公共生命周期、模态循环、字符翻译及主要堆分配路径已另行恢复；各类控件主过程、消息后端、OS 等待与绘图后端等仍未恢复完毕。原厂代码体尚保留，系统 C 重建目标继续进行。
