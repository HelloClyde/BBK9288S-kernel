# ROS 补充服务与核心覆盖审计

本批恢复 `src/kernel/ros/ros_misc_services.c` 的三个真实入口：内部系统状态查询（本恢复使用描述名 ref_sys）`02093268..02093274`、ref_sem `02093404..02093466`、iwup_tsk `02094B28..02094B30`。边界、EXT 和指针均使用 `native_flow.Image`／`build_system_c.immediate_value` 对固定原厂输入核对，SHA-256 为 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。

ref_sys 将状态字节 `02319E01` 零扩展为 32 位写入调用者地址，再返回零，无 PSR 服务边界。ref_sem 按原顺序校验 id（<=0 为 -35，>8 为 -52），通过 ROM `02252410` 读取根 `02319EC4`，按 `12*id` 定位，输出等待队首任务 id 和八位计数。任务 id 保留原厂 `delta*0x38e38e39` 低字乘积、算术右移三位再加一，非标准指针也不改成 C 除法。写第一个输出后才读 count，保留调用者输出与对象重叠的行为。iwup_tsk 是 SDK 导出入口，以普通 C 转发 wup_tsk。

## 验证

`tools/test_ros_misc_services.py` 在三个私有停机 QEMU guest 执行原厂入口、`02396000` 链接 C、`02700000` 异址 C，**722 组全部通过**：ref_sys 512、ref_sem 115、iwup_tsk 95。包含全部 256 状态字节、输出别名、错误次序、空／多节点队列、八位计数边界、非标准查询指针、负优先级、定时／非定时唤醒、context_flags 及 11 组外层 PSR。

所有全局／arena 字节和返回值精确相同，包括 TCB+68 临时 PSR；无 CCR 或内存屏蔽。ref_sem/iwup_tsk 服务保留入口 PSR、callee-save 与 SP；普通 C ref_sys 不承诺算术条件码。队列及计时器助手实际执行，只有 iwup_tsk 调度上下文转移使用返回夹具。未测真机、中断竞态或真实挂起／恢复，未打开 NAND 或 GUI。

私有栈审计通过：ref_sem 仅 24 字节既有 `service_reti` CPU 边界，无业务汇编；其 C 体及另两个 C 入口自身帧均为零。带 `-fstack-usage` 的对象与链接测试对象逐字节相同。边界自身压 PSR 4 字节，另外的 CALL 返回 PC 单列 4 字节；未将自身帧推成整个系统栈界限。

- 集成片段：`build/agent-ros-misc/profile-fragment.json`（functions/bindings/imports；imports 为空）。
- 三路报告：`build/agent-ros-misc/validation/ros-misc-validation.json`，逐例摘要同目录 `cases.json.gz`。
- 栈审计：`build/agent-ros-misc/ros-misc-own-stack-audit.json`。
- 核心归档审计：`build/ros-core-audit/ROS-core-recovery-audit.json`，全部静态引用及既有 C provider 的 API 槽明细为同目录 `ROS-core-reference-details.json`。
- 独立回归复现：`python firmware-rebuild/tools/test_ros_misc_services.py --profile firmware-rebuild/profiles/system-c-recovery-9288s.json --out firmware-rebuild/build/ros-misc-validation`。统一套件也会调用其 `exercise`；临时独立栈审计脚本仅作为初次交付证据，归档构建使用统一栈审计。

统一内核构建完成后运行可归档审计工具：

```powershell
python firmware-rebuild/tools/audit_ros_core.py
```

默认读取固定 `config.SOURCE`、当前统一／subsystems profile、`build/system-linked/native/opcode-map.json.gz`、`build/system-linked/kernel-system-C.bin` 及配套 metadata／构建收据。可用 `--kernel`、`--profile`、`--subsystems-profile`、`--opcode-map`、`--out` 指定同一构建的路径；不读取 agent fragment 或外部 SDK。

该工具核对原厂函数范围、所有静态引用、已知共享中部入口、唯一无引用片段和真实 ROS 导出表；同时直接读取成品 57 个 ROS 槽，要求每槽等于 metadata 中相应 C provider 的链接地址。对 subsystems profile 的全部其他 API 槽，只要其原厂目标已有统一 C provider，也要求成品继续指向同一个 C 符号。它拒绝陈旧 metadata／收据／profile 哈希和任何 provider 回退。静态审计通过不替代差分测试、CPU ABI 审计或动态 RETI／中断验证。

## 区域边界与未解决项

`020924AE` 是前一函数 `02092452..020924B0` 的末尾 RET；`020924B0..0209252A` 是音频／位流样本例程，调用者为 `02091DFC`，内部调用 BIOS `00000DCE`、`00000A8E`、`00000A12`、`0000097E` 与 `02092452`，按 16 位索引循环写入正负 `0x1000` 样本。它属于后续音频恢复，**不纳入 ROS 完成统计**。这里只识别边界及调用，不推断这些 BIOS 接口的完整语义。

ROS 业务区间从 `0209252A` 延续至 `02095212`；其后为现有字符分类入口。当前 81 个入口清单由 C145 内 36 项、flags 9、timers 7、init 3、pools 16、message-buffers 7、本批 misc 3 组成。下表是源码／计划归属 manifest，**不是各组测试完成收据**；pools 和 message-buffers 的验证由对应代理另行交付。

唯一未被函数 manifest 覆盖的是 `02094E9A..02094EA6` 的 12 字节：读取 PSR 到 R4/R5，AND R4,0xFF，写 PSR=R4，再写 PSR=R5，随后落入 schedule。没有 RET，也没有已知调用、分支、代码地址构造或对齐 ROM 指针指向其入口或内部。它是无引用 CPU 片段／后续清理候选，**未猜成函数、未重写、未算作必要 CPU 支持**。保留这个明确的未解决项，不据此宣称整个原厂 ROS 字节均已消除。

## 核心静态调用与引用审计

对固定候选代码视图 `02000E54..02099016` 做 Image 线性解码，并扫描整份原厂 body 中候选代码之外的所有对齐 32 位 ROM 指针。检测到指向 ROS 核心的 894 条静态引用：275 个 CALL、57 个 ROM 指针、562 个分支／跳转；没有指向核心的代码地址构造。没有未归属的目标。核心中的直接 CALL／JP 和代码地址构造没有跳向核心外的代码，也没有寄存器 CALL／JP。

三个跨函数 manifest 中部的转移均为已有共享 CPU 路径：

| 来源 | 目标 | 解释 |
| --- | --- | --- |
| 02094EBC | 02094F32 | 调度被延期时的 RETI，现有 schedule C gate／CPU 边界覆盖 |
| 02094F5E | 020950B6 | IRQ／timer 共用恢复尾部，现有 native_ros_irq_finish 覆盖 |
| 020950B0 | 02094F64 | IRQ／timer 共用恢复尾部，现有 native_ros_irq_finish 覆盖 |

静态扫描只能证明这里列出的编码引用；不能证明所有动态回调、堆栈返回地址、RETI 上下文或竞态。ROS 回调通过已恢复 IRQ／定时器的异常返回帧进入，任务通过已恢复调度器恢复上下文，仍应使用已有动态 ABI 与真实任务测试证明。ROM 指针扫描依赖四字节对齐和候选代码边界；不把数据似指令、任意字节模式或运行时构造地址视为可靠调用图。

## 核心全部入口及责任组

`profiles` 表示原 C145 清单；其余 group 对应独立 fragment 目录。所有结束地址均为不含边界。

| 起点 | 结束 | C 名称 | 责任组 |
| --- | --- | --- | --- |
| 0209252A | 02092600 | `native_ros_set_flg` | agent-flags |
| 02092600 | 02092644 | `native_ros_clr_flg` | agent-flags |
| 02092644 | 0209277C | `native_ros_twai_flg` | agent-flags |
| 0209277C | 020927DE | `native_ros_ref_flg` | agent-flags |
| 020927DE | 02092808 | `native_ros_loc_cpu` | agent-init |
| 02092808 | 02092842 | `native_ros_unl_cpu` | agent-init |
| 02092842 | 02092900 | `native_ros_snd_msg` | agent-flags |
| 02092900 | 020929F0 | `native_ros_trcv_msg` | agent-flags |
| 020929F0 | 02092A58 | `native_ros_ref_mbx` | agent-flags |
| 02092A58 | 02092AA6 | `native_ros_queue_move` | profiles |
| 02092AA6 | 02092AE6 | `native_ros_queue_remove` | profiles |
| 02092AE6 | 02092B5E | `native_ros_timer_insert` | profiles |
| 02092B5E | 02092BF0 | `native_ros_callback_insert` | profiles |
| 02092BF0 | 02092C36 | `native_ros_get_ver` | agent-timers |
| 02092C36 | 02092C98 | `native_ros_vcre_tsk` | profiles |
| 02092C98 | 02092CDE | `native_ros_ent_int` | profiles |
| 02092CDE | 020930F6 | `native_ros_sys_ini` | agent-init |
| 020930F6 | 02093116 | `native_ros_sys_sta` | profiles |
| 02093116 | 0209316E | `native_ros_vcre_mbf` | agent-mbf |
| 0209316E | 020931A4 | `native_ros_vchg_semcnt` | profiles |
| 020931A4 | 020931BE | `native_ros_vchk_timer` | agent-timers |
| 020931BE | 0209320E | `native_ros_vcre_mpl` | agent-pools |
| 0209320E | 02093268 | `native_ros_vcre_mpf` | agent-pools |
| 02093268 | 02093274 | `native_ros_ref_sys` | agent-ros-misc |
| 02093274 | 0209331C | `native_ros_sig_sem` | profiles |
| 0209331C | 02093404 | `native_ros_twai_sem` | profiles |
| 02093404 | 02093466 | `native_ros_ref_sem` | agent-ros-misc |
| 02093466 | 02093498 | `native_ros_set_tim` | profiles |
| 02093498 | 020934BE | `native_ros_get_tim` | profiles |
| 020934BE | 0209355A | `native_ros_dly_tsk` | profiles |
| 0209355A | 02093636 | `native_ros_def_cyc` | agent-timers |
| 02093636 | 020936E0 | `native_ros_act_cyc` | agent-timers |
| 020936E0 | 020937EE | `native_ros_def_alm` | agent-timers |
| 020937EE | 0209386C | `native_ros_ref_cyc` | agent-timers |
| 0209386C | 020938E2 | `native_ros_ref_alm` | agent-timers |
| 020938E2 | 020939A6 | `native_ros_sta_tsk` | profiles |
| 020939A6 | 020939D4 | `native_ros_ext_tsk` | profiles |
| 020939D4 | 02093A50 | `native_ros_ter_tsk` | profiles |
| 02093A50 | 02093A84 | `native_ros_dis_dsp` | profiles |
| 02093A84 | 02093AC8 | `native_ros_ena_dsp` | profiles |
| 02093AC8 | 02093B7A | `native_ros_chg_pri` | profiles |
| 02093B7A | 02093BC8 | `native_ros_rot_rdq` | profiles |
| 02093BC8 | 02093C72 | `native_ros_rel_wai` | profiles |
| 02093C72 | 02093CB2 | `native_ros_get_tid` | profiles |
| 02093CB2 | 02093D16 | `native_ros_task_clear_current` | profiles |
| 02093D16 | 02093D90 | `native_ros_task_query` | profiles |
| 02093D90 | 02093E02 | `native_ros_sus_tsk` | profiles |
| 02093E02 | 02093E74 | `native_ros_rsm_tsk` | profiles |
| 02093E74 | 02093F44 | `native_ros_tslp_tsk` | profiles |
| 02093F44 | 02094018 | `native_ros_wup_tsk` | profiles |
| 02094018 | 0209409C | `native_ros_can_wup` | profiles |
| 0209409C | 02094226 | `native_ros_tsnd_mbf` | agent-mbf |
| 02094226 | 02094426 | `native_ros_trcv_mbf` | agent-mbf |
| 02094426 | 0209459C | `native_ros_ref_mbf` | agent-mbf |
| 0209459C | 020946B8 | `native_ros_tget_blk` | agent-pools |
| 020946B8 | 02094784 | `native_ros_rel_blk` | agent-pools |
| 02094784 | 02094882 | `native_ros_tget_blf` | agent-pools |
| 02094882 | 0209494E | `native_ros_rel_blf` | agent-pools |
| 0209494E | 02094A22 | `native_ros_ref_mpl` | agent-pools |
| 02094A22 | 02094B28 | `native_ros_ref_mpf` | agent-pools |
| 02094B28 | 02094B30 | `native_ros_iwup_tsk` | agent-ros-misc |
| 02094B30 | 02094B38 | `native_ros_iset_flg` | agent-flags |
| 02094B38 | 02094B40 | `native_ros_isnd_msg` | agent-flags |
| 02094B40 | 02094B48 | `native_ros_isig_sem` | profiles |
| 02094B48 | 02094B52 | `native_ros_ipsnd_mbf` | agent-mbf |
| 02094B52 | 02094B5C | `native_ros_ipget_blk` | agent-pools |
| 02094B5C | 02094B64 | `native_ros_irel_blk` | agent-pools |
| 02094B64 | 02094B6E | `native_ros_ipget_blf` | agent-pools |
| 02094B6E | 02094B76 | `native_ros_irel_blf` | agent-pools |
| 02094B76 | 02094BF8 | `native_ros_mbf_ring_send` | agent-mbf |
| 02094BF8 | 02094C80 | `native_ros_mbf_ring_receive` | agent-mbf |
| 02094C80 | 02094CA0 | `native_ros_pool_shift_lower` | agent-pools |
| 02094CA0 | 02094CC0 | `native_ros_pool_shift_higher` | agent-pools |
| 02094CC0 | 02094D92 | `native_ros_pool_allocate` | agent-pools |
| 02094D92 | 02094E9A | `native_ros_pool_release` | agent-pools |
| 02094EA6 | 02094EC2 | `native_ros_schedule` | profiles |
| 02094EC2 | 02094ED2 | `native_ros_schedule_save_context` | profiles |
| 02094ED2 | 02094F34 | `native_ros_schedule_select` | profiles |
| 02094F34 | 02094FEC | `native_ros_ret_int` | profiles |
| 02094FEC | 020950EC | `native_ros_ret_tmr` | profiles |
| 020950EC | 02095212 | `native_ros_sys_clk` | profiles |

## SDK ROS 导出槽完整清单

按 SDK `vendor/Down_Include/RT_table/RT_OS.h` 去掉注释后的 57 个字段，原厂 ROS 表为 `02000A7C..02000B60`。57/57 槽准确指向上述 manifest 入口，包含仍由 pools／message-buffers 小组验证的入口。内部查询与助手不一定由该 SDK 表导出，因此另外进行前述连续区间和直接引用审计。

| 槽 | ROM 地址 | SDK 字段 | 原厂入口 | 责任组 |
| --- | --- | --- | --- | --- |
| 0 | 02000A7C | `ros33_sta_tsk` | 020938E2 | profiles |
| 1 | 02000A80 | `ros33_ext_tsk` | 020939A6 | profiles |
| 2 | 02000A84 | `ros33_ter_tsk` | 020939D4 | profiles |
| 3 | 02000A88 | `ros33_dis_dsp` | 02093A50 | profiles |
| 4 | 02000A8C | `ros33_ena_dsp` | 02093A84 | profiles |
| 5 | 02000A90 | `ros33_chg_pri` | 02093AC8 | profiles |
| 6 | 02000A94 | `ros33_rot_rdq` | 02093B7A | profiles |
| 7 | 02000A98 | `ros33_rel_wai` | 02093BC8 | profiles |
| 8 | 02000A9C | `ros33_get_tid` | 02093C72 | profiles |
| 9 | 02000AA0 | `ros33_sus_tsk` | 02093D90 | profiles |
| 10 | 02000AA4 | `ros33_rsm_tsk` | 02093E02 | profiles |
| 11 | 02000AA8 | `ros33_tslp_tsk` | 02093E74 | profiles |
| 12 | 02000AAC | `ros33_wup_tsk` | 02093F44 | profiles |
| 13 | 02000AB0 | `ros33_can_wup` | 02094018 | profiles |
| 14 | 02000AB4 | `ros33_sig_sem` | 02093274 | profiles |
| 15 | 02000AB8 | `ros33_twai_sem` | 0209331C | profiles |
| 16 | 02000ABC | `ros33_set_flg` | 0209252A | agent-flags |
| 17 | 02000AC0 | `ros33_clr_flg` | 02092600 | agent-flags |
| 18 | 02000AC4 | `ros33_twai_flg` | 02092644 | agent-flags |
| 19 | 02000AC8 | `ros33_snd_msg` | 02092842 | agent-flags |
| 20 | 02000ACC | `ros33_trcv_msg` | 02092900 | agent-flags |
| 21 | 02000AD0 | `ros33_ret_int` | 02094F34 | profiles |
| 22 | 02000AD4 | `ros33_ent_int` | 02092C98 | profiles |
| 23 | 02000AD8 | `ros33_loc_cpu` | 020927DE | agent-init |
| 24 | 02000ADC | `ros33_unl_cpu` | 02092808 | agent-init |
| 25 | 02000AE0 | `ros33_set_tim` | 02093466 | profiles |
| 26 | 02000AE4 | `ros33_get_tim` | 02093498 | profiles |
| 27 | 02000AE8 | `ros33_dly_tsk` | 020934BE | profiles |
| 28 | 02000AEC | `ros33_def_cyc` | 0209355A | agent-timers |
| 29 | 02000AF0 | `ros33_act_cyc` | 02093636 | agent-timers |
| 30 | 02000AF4 | `ros33_def_alm` | 020936E0 | agent-timers |
| 31 | 02000AF8 | `ros33_ret_tmr` | 02094FEC | profiles |
| 32 | 02000AFC | `ros33_get_ver` | 02092BF0 | agent-timers |
| 33 | 02000B00 | `ros33_tsnd_mbf` | 0209409C | agent-mbf |
| 34 | 02000B04 | `ros33_trcv_mbf` | 02094226 | agent-mbf |
| 35 | 02000B08 | `ros33_tget_blk` | 0209459C | agent-pools |
| 36 | 02000B0C | `ros33_rel_blk` | 020946B8 | agent-pools |
| 37 | 02000B10 | `ros33_tget_blf` | 02094784 | agent-pools |
| 38 | 02000B14 | `ros33_rel_blf` | 02094882 | agent-pools |
| 39 | 02000B18 | `ros33_iwup_tsk` | 02094B28 | agent-ros-misc |
| 40 | 02000B1C | `ros33_isig_sem` | 02094B40 | profiles |
| 41 | 02000B20 | `ros33_iset_flg` | 02094B30 | agent-flags |
| 42 | 02000B24 | `ros33_isnd_msg` | 02094B38 | agent-flags |
| 43 | 02000B28 | `ros33_ipsnd_mbf` | 02094B48 | agent-mbf |
| 44 | 02000B2C | `ros33_ipget_blk` | 02094B52 | agent-pools |
| 45 | 02000B30 | `ros33_ipget_blf` | 02094B64 | agent-pools |
| 46 | 02000B34 | `ros33_irel_blk` | 02094B5C | agent-pools |
| 47 | 02000B38 | `ros33_irel_blf` | 02094B6E | agent-pools |
| 48 | 02000B3C | `ros33_vcre_tsk` | 02092C36 | profiles |
| 49 | 02000B40 | `ros33_vcre_mbf` | 02093116 | agent-mbf |
| 50 | 02000B44 | `ros33_vcre_mpl` | 020931BE | agent-pools |
| 51 | 02000B48 | `ros33_vcre_mpf` | 0209320E | agent-pools |
| 52 | 02000B4C | `ros33_vchg_semcnt` | 0209316E | profiles |
| 53 | 02000B50 | `ros33_vchk_timer` | 020931A4 | agent-timers |
| 54 | 02000B54 | `ros33_sys_clk` | 020950EC | profiles |
| 55 | 02000B58 | `ros33_sys_sta` | 020930F6 | profiles |
| 56 | 02000B5C | `ros33_sys_ini` | 02092CDE | agent-init |
