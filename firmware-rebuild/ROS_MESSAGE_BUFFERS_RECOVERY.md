# ROS 消息缓冲恢复

`src/kernel/ros/ros_message_buffers.c` 恢复消息缓冲创建、定时发送／接收、状态查询、ISR 轮询发送和两个环形缓冲帮助入口。消息长度头编码、循环复制、直接交接、等待节点更新、发送者补充扫描和超时计算均为 C；只有三个标准 PSR／RETI 服务边界使用必要汇编。

| 入口 | 原厂范围（末端不含） | ABI |
| --- | --- | --- |
| vcre_mbf | `02093116..0209316E` | `int(id, buffer, capacity, maximum)` |
| tsnd_mbf | `0209409C..02094226` | `int(id, message, size, timeout)` |
| trcv_mbf | `02094226..02094426` | `int(message, size_out, id, timeout)` |
| ref_mbf | `02094426..0209459C` | `int(unsigned output[4], id)` |
| ipsnd_mbf | `02094B48..02094B52` | `int(id, message, size)`，调用 tsnd_mbf 的 timeout=0 |
| mbf_ring_send | `02094B76..02094BF8` | `int(record*, message, size)` |
| mbf_ring_receive | `02094BF8..02094C80` | `int(record*, message)` |

`0209459C` 开始属于 pool 服务，`02094B52..02094B76` 是 pool 包装，`02094C80` 开始属于 pool 内部帮助函数；本组与其没有函数范围重叠。参数顺序及公开槽位根据 SDK `RT_table/RT_OS.h` 核实；ref_mbf 和两个环形帮助入口按机器调用约定恢复。EXT、分支目标经 `native_flow.Image` 与 `immediate_value` 核对，完整原厂指令记录见 `build/agent-mbf/original-disassembly.txt`。

## 数据布局与原厂行为

40 字节描述符的接收／发送等待队列在偏移 0／8；begin/end/read/write 在 16／20／24／28，signed maximum 在 32，empty 字节在 36。创建／发送／接收／查询分别从 ROM `022523FC/0225244C/02252450/02252454` 读取根指针，本输入均为 `02319FA8`，编号 1..8、步长 40。TCB 偏移 36 保存消息指针，偏移 40 在发送等待时保存长度，在接收等待时保存长度输出指针；已有公共 TCB 中该区域仍保持 opaque，本文件用经校验的私有访问器读取。

- vcre_mbf 对 id<=0 返回 -35，id>8 返回 -52，maximum<=0 返回 -33。非零容量必须至少 maximum+4；比较保留 32 位加法环绕及 signed 比较，零容量合法。创建仅写 begin/end/read/write/maximum，保留队列与 empty 字节。
- tsnd_mbf 在中断／禁止调度状态仅拒绝非零超时，轮询发送仍可用；trcv_mbf 即使 timeout=0 也拒绝该上下文。其后按原厂次序检查编号、长度、超时、存在性和最大长度。timeout<-1 返回 -33，无立即结果的轮询返回 -85。
- 发送先直接满足一个等待接收者：先写长度，再逐字节复制并更新接收任务的消息指针。没有接收者才尝试环形存储；失败且可等待时将任务加入发送队列，设置 wait_flags 0x80。接收等待设置 0x100；有限超时使用真实 timer_insert，-1 不入定时链。
- 环形消息使用 4 字节 little-endian 长度头，头与负载均可跨环尾。begin==end 返回 -2；发送在 read==write 且 empty==0 时返回 -1，成功返回 1；接收在 empty==1 时返回 -1，成功返回消息长度。环形帮助函数在入口捕获边界及游标，最后写新游标和必要 empty 字节，保留输入与存储重叠时的复制次序。
- 零容量接收可直接取得等待发送者的数据。取走环形消息后会扫描发送等待链，尝试把各发送者补入缓冲；某个大消息失败后仍继续尝试后面的小消息。成功者写返回槽、移除定时链、移动至相应就绪队列；条件位、上下文 flags 和保存栈槽按原厂规则处理。
- ref_mbf 的输出依次为接收等待者编号、发送等待者编号、下一消息长度、可用负载容量。编号使用原厂低 32 位乘积 `delta*0x38E38E39` 再 signed>>3 加一。长度头查询逐字节写输出并重新读取输出累计值，保留 alias；可用容量扣除 4 字节长度头。无环形空间时从发送队首获取长度。SYSTIME、TCB 及描述符填充不额外写入。

## 独立对照与 CPU 边界

```powershell
python firmware-rebuild/tools/test_ros_message_buffers.py
```

工具将主 profile 快照和本组 `build/agent-mbf/profile-fragment.json` 合并，在私有目录使用 `link_c_module.build` 链接 `02396000` 与 `02700000`，分别加载到两份原厂私有 QEMU guest，与第三份未修改的原厂 guest 对照。全部 queue/timer/ring 帮助函数真实执行，只有 scheduler 返回用夹具隔离。各例比较全部 arena 与 ROS 全局区域、返回值、调用事件、TCB68、外层服务 PSR、C33 保存寄存器及 SP。没有默认屏蔽条件码差异。

结果与用例摘要分别写入 `message-buffers-validation.json`、`message-buffers-cases.json.gz`；首个差异如存在会留在独立 `message-buffers-first-difference.json`。覆盖错误次序、容量／最大长度、零容量、环形头与负载跨界、full/empty、直接交接、有限与无限等待、tick/epoch 环绕、发送链补充、输出 alias 和上下文。巨大或负数的恶意环形长度可能执行数十亿次复制，不将这些未终止的 malformed 路径声称为完整运行验证。

独立结果 **PASS，988 组三路对照**：vcre_mbf 280、tsnd_mbf 197、trcv_mbf 114、ref_mbf 124、ipsnd_mbf 20、mbf_ring_send 139、mbf_ring_receive 114。包括非零高字节长度头、256 字节跨界消息、等待队列编号、其他等待位的保留，以及重叠输入／输出。所有观察 RAM 与 TCB68 均严格相等，无条件码归一化。C 源码 SHA256 为 `51260606c82c57258c660e272459cc4b451ddb06e9d451e034d6483d9d408ebf`。

`message-buffers-own-stack-audit.json` 使用现有 `cpu_boundary` 和 `own_frame` 审计已链接指令。三个 24 字节服务边界共 72 字节，均匹配现有 `service_reti` 模板；C 体 tsnd_mbf 自身帧 20 字节、trcv_mbf 24 字节，其余入口自身帧 0。不包含 callee、调用返回 PC 或中断帧，不是整机栈预算。

## 合入与验证范围

fragment 包含 functions、bindings、imports 和 ABI；系统总测试可按定时器组相同方式调用 `test_ros_message_buffers.exercise`，selected 传 only 集合，full 累计 per_function/cases/scope。共享 profile、公共头及总测试由主代理统一整合。

本批仅为固定原厂输入和固定工具链/QEMU 的独立模块验证，不证明阻塞任务已通过实际调度恢复。没有运行整机 GUI、NAND、USB/SD、真机或打包，也没有触碰 alpha.28、原始 NAND、Git 或刷机。全量引用重定位、整机回归与归档由主代理统一完成。
