# 堆分配与字节运行库

本批新增 `src/kernel/memory/runtime_heap.c`、`src/runtime/libc/runtime_memory.c` 和 `src/runtime/libc/native_runtime.h`，恢复 22 个原生入口。覆盖五项公开 CRTL 接口及其分割、回收、合并和元数据搬移逻辑，也包含常用的字节／字符串操作。堆状态继续使用原厂固定地址，未重新定义原有 RAM 或改变堆起点。

| 原入口 | C 实现 |
| --- | --- |
| `02097176` | native_heap_allocate：查找空闲块、拆分或从顶部增长 |
| `0209727A` | native_heap_init：对齐边界并初始化游标 |
| `020972B4` | native_runtime_malloc：信号量 4 保护下分配 |
| `020972DA` | native_runtime_calloc：按原厂规则对齐元素并清零 |
| `02097312` | native_runtime_realloc：分配、查询旧块、复制并释放 |
| `02097392` | native_heap_block_size：原厂大小查询及掩码 |
| `020973CA` | native_heap_release：合并相邻空闲块、收回顶端 |
| `02097514` | native_runtime_free：信号量 4 保护下释放 |
| `020979BA` / `020979CC` | 两个方向的 8 字节描述符搬移 |
| `020979E8` | native_runtime_zero_bytes |
| `020979F2` / `02097A06` / `02097A1A` | strcat／strchr／strcmp |
| `02097A2C` / `02097A38` / `02097A52` | strlen／strncmp／strncpy |
| `02097A6E` / `02097A84` / `02097ABA` | strrchr／strstr／strcpy |
| `02097AC6` / `02097AD6` | memcpy／memmove |

描述符为 `{data, size_flags}`，共 8 字节，大小最低位表示占用。数据从低地址向上增长，描述符从高地址向下增长。`0231A790..0231A7A0` 分别保存原始起点、表高端、数据末端、下一个空描述符位置及描述符数；ENOMEM 使用原地址 `02268278`。C 结构有大小断言，所有共享字段访问保持 volatile。

`src/kernel/abi/native_runtime_table.c` 把固定 `0200021C` 的六槽 CRTL 表恢复为有类型的 C：malloc、void free、calloc、realloc、InitMalloc、保留零槽。`02000210` 的根指针及所有槽偏移保持原样。表参与最终链接，源码哈希纳入候选预检和验收，不能编辑表后继续误用旧镜像。此前 FS／GUI／ROS 的 557 槽基线保持不变，本批另有这六槽。

本机固定 SDK `RT_table/RelocationTable.h` 核实 free 的 void 声明；`RT_GUI.h` 的 BlockDataFree 与 `guiGdi.h` 的 16 字节块池布局共同核实 `native_gui_block_free` 的 void 声明。相应 C 调用者已纠正，测试不再把偶然 R4 残值当作这些接口的规定返回值。内部 raw release 的调用点也不消费 R4；其依据与 SDK 文件 SHA 一并记录在 ABI 索引。

原厂兼容细节保留，未借恢复阶段替换为现代 libc 行为：

- calloc 的元素大小大于 2 时，先将每个元素大小向上对齐四字节，再乘数量；乘积按 32 位回绕。
- 分配器在检查空闲块前先检查数据区／描述符区间隙；即使已有空闲块，也保留这个顺序。
- 大小查询还扫描一个空描述符，并只清最高位、保留最低占用位。realloc 因此可能多复制一个字节；旧指针查找失败时也保留已经分配的新块未被释放的原厂行为。
- strstr 在部分匹配失败后重试当前失配字节，会漏掉某些重叠匹配，例如 `aaaab`／`aaab`。字符查询比较完整 32 位参数，没有擅自截断成 char。
- memcpy 保持向前逐字节复制的重叠结果；memmove 保持原厂的有符号地址比较。字节访问使用 volatile，避免优化器以标准库前提改变这些实际行为。
- 内部描述符搬移和清零循环没有零长度前置检查；超大 calloc 乘积也可能绕回分配检查。本地对照明确不把这些多十亿次写入路径作为可终止用例，相关排除项写入收据，不能据此宣称这些异常输入已完整运行验证。

`tools/test_runtime_heap.py` 的 1,787 组动作对照原厂、统一 C 和异址 C：检查完整私有 arena、五个堆全局、errno、返回值、保存寄存器／SP 和信号量调用参数。分配失败、边界／对齐、空闲块拆分、双邻块合并、末端回收、非法指针及 realloc 均覆盖。22 组连续分配／释放序列保留每步记录，全部释放后还检查元数据游标和计数恢复。字节与字符串测试包含有界重叠、填零、高字节、搜索失败和计数边界。只有 ROS wait／signal 的函数体为明确夹具，堆逻辑和字节例程实际执行。

隔离 NAND 的完整 GUI 另通过实际 CRTL 导出表调用：写入 16 字节 malloc 负载，验证 calloc(3,3) 的 12 个零字节，再用 realloc 保留负载并释放三个分配。没有堆或信号量夹具，实际 ROS 信号量 4 执行；正在运行的堆不会被 InitMalloc 重置。原生控件、编辑框、四种模态对话框、资源管理／文件读取、设置、时间和 USB class/BOT/SCSI 另行回归。

这里只恢复上述逻辑，不代表整个运行库、ROS、文件系统或全系统已完成。后续批次已恢复信号量与共用队列算法，见 [ROS_SYNC_RECOVERY.md](ROS_SYNC_RECOVERY.md)；调度器已进一步恢复三个入口，见 [ROS_SCHEDULER_RECOVERY.md](ROS_SCHEDULER_RECOVERY.md)；其余任务／中断、锁／等待、窗口类、绘图和各控件后端仍有原生依赖；旧函数体及未解析引用仍保留。所有验证使用固定 QEMU，没有刷写真机，也没有证明整机调用链与中断嵌套的最大栈。
