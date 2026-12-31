# C1741 界面模块现状审计（2026-12-13）

全系统恢复目标仍暂停。本文是文档只读审计；发布目录验证另见 [../PUBLICATION_VALIDATION.json](../PUBLICATION_VALIDATION.json)。文档审计自身的执行范围与发布目录后续验证分别记录。

基准是冻结的 C1741 原厂恢复源码（sourceZIP身份见下方SHA），对应仓库内 `firmware-rebuild/`。1276 个输入文件已逐 SHA 核对，profile 为 `8a131f37ace5c6f7ac778cf65d27a89a36f3da5bbfdf2142df8b8f5cc2f6b13e`，sourceZIP 为 `c7dd6e42c50bb75e6d567ea77dc9f85500e5502639cf4916f1b17d0e23331ec1`。1741 个原入口是**已选源码覆盖数量，不是系统完成百分比**。目录里存在的草稿、未选C和旧说明不自动算入此数。

**当前已通过**：C1741 main/moved、类型回调、自身栈、metadata、ROS、Open/Count 等八项检查；源码 ZIP 在新目录复编，1276 源文件保持相同，806 个二进制产品逐名、大小和 SHA 一致，每布局358个C对象。它证明构建可复现和规定静态/小运行门通过，不证明全部UI业务、真实系统启动或真机验收。

**两条开发线分开**：本报告是原厂系统 C 恢复。此前 alpha.28 的 XP 开始菜单/状态栏/桌面、壁纸、资源管理增强、USB Debug/触摸/文件传输、开机图片/音乐等升级成果保持独立，尚未统一迁入C1741；不能从原厂应用已有C入口推导增强功能已恢复。

## 当前构建与证据边界

- 统一构建收据：[UNIFIED-BUILD-r1.json](../validation/C1741_UNIFIED_BUILD.json)。
- 真正sourceZIP fresh收据：[fresh-verification.json](../validation/C1741_FROZEN_FRESH.json)。
- GUI严格比较：历史C1612的UI23全部正常执行、检查点像素一致，但内部raw与旧projection终态仍为FAIL；独立65检查点类型身份分析是另一个限定域结果，未改写raw失败。
- 以下“历史”结果对应各自封存镜像，不冒充C1741新运行。JSON附每组C源码与C1612源码相同/改动情况；源码相同也不能代替新镜像完整运行。

## 已纳入profile的模块清单

| 模块 | 原入口数 | C源码组数 | 当前结论 |
| --- | ---: | ---: | --- |
| 桌面管理器 | 77 | 11 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 启动器／十分类列表／程序装载 | 42 | 9 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 状态栏／时钟窗口／电源图标 | 9 | 4 | 已纳入C1741构建；运行范围与未闭合项见下 |
| GUI初始化、字体注册、桌面和输入启动 | 58 | 7 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 消息、队列、分派和事件输入 | 65 | 12 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 窗口、对话框、焦点、公共控件生命周期 | 116 | 18 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 基本控件公共注册／状态 | 11 | 2 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 按钮／单选框 | 11 | 6 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 静态文本／图片控件 | 3 | 1 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 列表框 | 21 | 7 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 单行编辑框 | 13 | 3 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 组合框及Edit共同注册 | 8 | 4 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 多行编辑控件 | 24 | 8 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 树形控件 | 30 | 4 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 工具栏 | 9 | 3 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 进度条 | 3 | 1 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 滑块控件 | 39 | 2 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 菜单／弹出菜单 | 56 | 10 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 原生GIF解码／控件 | 8 | 5 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 输入法／手写支持 | 54 | 15 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 系统Help窗口 | 3 | 1 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 绘图／字体／DC／区域其余C支持 | 313 | 66 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 原厂资源管理器 | 32 | 10 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 系统文件选择框 | 25 | 6 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 系统设置与配置持久化 | 41 | 6 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 时间设置／闹钟服务 | 50 | 9 | 已纳入C1741构建；运行范围与未闭合项见下 |
| 内置词典／搜索／词典服务 | 114 | 23 | 已纳入C1741构建；运行范围与未闭合项见下 |

### 桌面管理器

桌面窗口链、活动窗口、Z序、输入过滤、键盘／触摸路由、菜单、移动／滚动、可见区域及桌面定时器。

**已选源码**：[desktop_damage.c](../../firmware-rebuild/src/shell/desktop/desktop_damage.c)（7入口）；[desktop_filters.c](../../firmware-rebuild/src/shell/desktop/desktop_filters.c)（12入口）；[desktop_lifecycle.c](../../firmware-rebuild/src/shell/desktop/desktop_lifecycle.c)（17入口）；[desktop_manager_dispatch.c](../../firmware-rebuild/src/shell/desktop/desktop_manager_dispatch.c)（2入口）；[desktop_menu.c](../../firmware-rebuild/src/shell/desktop/desktop_menu.c)（4入口）；[desktop_mouse.c](../../firmware-rebuild/src/shell/desktop/desktop_mouse.c)（1入口）；[desktop_move.c](../../firmware-rebuild/src/shell/desktop/desktop_move.c)（1入口）；[desktop_proc.c](../../firmware-rebuild/src/shell/desktop/desktop_proc.c)（1入口）；[desktop_scroll.c](../../firmware-rebuild/src/shell/desktop/desktop_scroll.c)（1入口）；[desktop_support.c](../../firmware-rebuild/src/shell/desktop/desktop_support.c)（25入口）；[desktop_timers.c](../../firmware-rebuild/src/shell/desktop/desktop_timers.c)（6入口）。

**已有验证**：当前已选入口全量编译／移址／重编；历史桌面族对照范围见原恢复说明，未把早期运行结果当作C1741整机启动验收。

**尚未完成**：完整系统GUI任务尚未纳入；桌面管理器存在不等于启动器及全部后台任务已闭合。

**动态依赖**：真实窗口／类回调、MouseHook、消息队列、ROS唤醒和IRQ时序。

**当前生产对象仍直接调用的profile导入**：`native_runtime_backend_exit` → `0x209716e`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；[desktop-doc](../../firmware-rebuild/DESKTOP_RUNTIME_FS_RECOVERY.md)。

### 启动器／十分类列表／程序装载

分类列表、内置／下载项目遍历、主窗口和Home回调、程序文件校验／装载、USB面板、每日提示及资源访问。

**已选源码**：[launcher_daily_tip.c](../../firmware-rebuild/src/shell/launcher/launcher_daily_tip.c)（3入口）；[launcher_downloads.c](../../firmware-rebuild/src/shell/launcher/launcher_downloads.c)（1入口）；[launcher_flow_geometry.c](../../firmware-rebuild/src/shell/launcher/launcher_flow_geometry.c)（3入口）；[launcher_font_reload.c](../../firmware-rebuild/src/shell/launcher/launcher_font_reload.c)（1入口）；[launcher_home.c](../../firmware-rebuild/src/shell/launcher/launcher_home.c)（1入口）；[launcher_policy.c](../../firmware-rebuild/src/shell/launcher/launcher_policy.c)（12入口）；[launcher_program_loader.c](../../firmware-rebuild/src/shell/launcher/launcher_program_loader.c)（3入口）；[launcher_resource_access.c](../../firmware-rebuild/src/shell/launcher/launcher_resource_access.c)（12入口）；[launcher_usb_panel.c](../../firmware-rebuild/src/apps/usb/launcher_usb_panel.c)（6入口）。

**已有验证**：C1451保留252组GUI事件/连接/Raw及2234组Loader、主布局和fresh记录；其中特定真实堆/FS路径有独立迁移收据。当前完整C1741镜像未重跑整组Launcher业务。

**尚未完成**：原厂主过程2041C14、GUI任务203863E等仍未全部纳入；刷新资源2066F0C、音频/电源200867C等普通边界仍留在imports。旧Home14/格式化trace-model并非完整GUI/堆验收。

**动态依赖**：AppEntry/PFUN、下载程序入口、列表控件、窗口生命周期及旧普通业务边界。

**当前生产对象仍直接调用的profile导入**：`native_launcher_backend_audio` → `0x200867c`；`native_launcher_backend_refresh_resources` → `0x2066f0c`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `C1451-unified-source-36945790e315/DELIVERY.json`（SHA-256 `45ffb58ecdfee5192c91699e63921a02bc15049d41484cb4a419c5141865b476`；历史本地证据未随本页发布）。

### 状态栏／时钟窗口／电源图标

完整Status1303、真实shell-visible getter、主状态栏构造与创建、Clock回调/构造/模态循环、PowerStatus两入口。

**已选源码**：[gui_power_status.c](../../firmware-rebuild/src/services/power/gui_power_status.c)（2入口）；[status_clock.c](../../firmware-rebuild/src/shell/status/status_clock.c)（3入口）；[status_constructor.c](../../firmware-rebuild/src/shell/status/status_constructor.c)（2入口）；[status_window.c](../../firmware-rebuild/src/shell/status/status_window.c)（2入口）。

**已有验证**：9个入口已进C1741；4TU的封稿/私有/SDK对象一致、实际回调重定位门及主/移址的whole+probe四份最终ELF真实FUNC/地址检查均通过。

**尚未完成**：尚无本批真实Status/Clock GUI差分运行PASS。9入口的直接44个命名C依赖已纳入，但严格GUI启动仍缺真实宽高producer任务及18普通供应者。

**动态依赖**：MainCreate52 callback24→真实窗口回调，捕获/定时器/消息循环/绘图及退出后窗口寿命。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `next-core1725-integration/CALLBACK-AND-CLOSURE-GATES.json`（SHA-256 `f54ce583801b9326b05fa13fe28e824ea6669d6d1d7b9cd25663c66aa410939f`；历史本地证据未随本页发布）；来源 `status1725-gui-runtime-preparation/GUI-RUNTIME-PLAN.json`（SHA-256 `0f190b1d62b96a4e38f23dd34eaac177582a7c1a43c24a7b3bd2da8738baa6c2`；历史本地证据未随本页发布）。

### GUI初始化、字体注册、桌面和输入启动

六阶段InitGUI/TerminateGUI及GDI、VBF/Raw字体、类注册、桌面、定时器、队列、IAL初始化。

**已选源码**：[gui_lifecycle.c](../../firmware-rebuild/src/gui/core/gui_lifecycle.c)（8入口）；[gui_lifecycle_classes.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_classes.c)（10入口）；[gui_lifecycle_colors.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_colors.c)（2入口）；[gui_lifecycle_desktop.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_desktop.c)（5入口）；[gui_lifecycle_input.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_input.c)（10入口）；[gui_lifecycle_registries.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_registries.c)（10入口）；[gui_lifecycle_vbf.c](../../firmware-rebuild/src/gui/core/gui_lifecycle_vbf.c)（13入口）。

**已有验证**：当前构建/移址/fresh通过；历史Alarm/UI自然GUI运行调用真实InitGUI、堆、字体和队列；IME文档另记录真实ROS软件任务链。

**尚未完成**：旧Alarm/UI23前置直接初始化部分GUI/ROS状态和屏幕尺寸，测试结论只在该输入域成立，不能据此宣称完整真实系统启动。

**动态依赖**：FontOps/IAL/GAL动态方法、ROS任务/信号量、MMIO与物理IRQ。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）；[ime-scope](../../firmware-rebuild/IME_RECOVERY_SCOPE.md)；来源 `status1725-gui-runtime-preparation/GUI-RUNTIME-PLAN.json`（SHA-256 `0f190b1d62b96a4e38f23dd34eaac177582a7c1a43c24a7b3bd2da8738baa6c2`；历史本地证据未随本页发布）。

### 消息、队列、分派和事件输入

Send/Dispatch/Post/Get/Peek、通知/绘制/定时器优先序、键盘翻译、RawEvent和GUI连接。

**已选源码**：[gui_connection.c](../../firmware-rebuild/src/gui/core/gui_connection.c)（6入口）；[gui_dispatch.c](../../firmware-rebuild/src/gui/events/gui_dispatch.c)（10入口）；[gui_empty_messages.c](../../firmware-rebuild/src/gui/events/gui_empty_messages.c)（1入口）；[gui_event_hardware.c](../../firmware-rebuild/src/gui/events/gui_event_hardware.c)（7入口）；[gui_event_input.c](../../firmware-rebuild/src/gui/events/gui_event_input.c)（14入口）；[gui_event_queue.c](../../firmware-rebuild/src/gui/events/gui_event_queue.c)（7入口）；[gui_get_message.c](../../firmware-rebuild/src/gui/events/gui_get_message.c)（2入口）；[gui_key_translate.c](../../firmware-rebuild/src/gui/events/gui_key_translate.c)（2入口）；[gui_message_poll.c](../../firmware-rebuild/src/gui/events/gui_message_poll.c)（2入口）；[gui_messages.c](../../firmware-rebuild/src/gui/events/gui_messages.c)（10入口）；[gui_queue_lifecycle.c](../../firmware-rebuild/src/gui/events/gui_queue_lifecycle.c)（3入口）；[gui_raw_event.c](../../firmware-rebuild/src/gui/events/gui_raw_event.c)（1入口）。

**已有验证**：C1451实际GUI事件/连接/Raw252记录及fresh复测；UI23实际队列/按键/触摸/EmptyMessages调用有历史记录。当前typed门只执行其规定的两个间接调用，不能当全消息空间验证。

**尚未完成**：678C8、680B8、67A02、679F8事件/电源普通供应者仍在profile导入；物理输入与异步IRQ全链不是软件域验证。

**动态依赖**：消息接收者、WindowProc、OnIdle、MouseHook、ROS事件与硬件回调。

**当前生产对象仍直接调用的profile导入**：`native_gui_event_backend_678C8` → `0x20678c8`；`native_gui_event_backend_679F8` → `0x20679f8`；`native_gui_event_backend_67A02` → `0x2067a02`；`native_gui_event_backend_680B8` → `0x20680b8`；`native_launcher_backend_audio` → `0x200867c`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `C1451-unified-source-36945790e315/DELIVERY.json`（SHA-256 `45ffb58ecdfee5192c91699e63921a02bc15049d41484cb4a419c5141865b476`；历史本地证据未随本页发布）；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）。

### 窗口、对话框、焦点、公共控件生命周期

主窗口／子控件创建销毁、对象查询、类/几何/绘制服务、默认处理、DialogBox/EndDialog、焦点/Tab和滚动条服务。

**已选源码**：[gui_control.c](../../firmware-rebuild/src/gui/controls/gui_control.c)（6入口）；[gui_control_text_helpers.c](../../firmware-rebuild/src/gui/controls/gui_control_text_helpers.c)（2入口）；[gui_default_dialog.c](../../firmware-rebuild/src/gui/dialog/gui_default_dialog.c)（1入口）；[gui_default_proc.c](../../firmware-rebuild/src/gui/window/gui_default_proc.c)（2入口）；[gui_dialog.c](../../firmware-rebuild/src/gui/dialog/gui_dialog.c)（3入口）；[gui_dialog_message.c](../../firmware-rebuild/src/gui/dialog/gui_dialog_message.c)（1入口）；[gui_dialog_navigation.c](../../firmware-rebuild/src/gui/dialog/gui_dialog_navigation.c)（3入口）；[gui_dialog_ops.c](../../firmware-rebuild/src/gui/dialog/gui_dialog_ops.c)（7入口）；[gui_focus.c](../../firmware-rebuild/src/gui/window/gui_focus.c)（7入口）；[gui_focus_rect.c](../../firmware-rebuild/src/gui/graphics/gui_focus_rect.c)（1入口）；[gui_main_window.c](../../firmware-rebuild/src/gui/window/gui_main_window.c)（4入口）；[gui_objects.c](../../firmware-rebuild/src/gui/core/gui_objects.c)（19入口）；[gui_window_classes.c](../../firmware-rebuild/src/gui/window/gui_window_classes.c)（11入口）；[gui_window_default_core.c](../../firmware-rebuild/src/gui/window/gui_window_default_core.c)（8入口）；[gui_window_geometry.c](../../firmware-rebuild/src/gui/window/gui_window_geometry.c)（16入口）；[gui_window_input_scroll.c](../../firmware-rebuild/src/gui/window/gui_window_input_scroll.c)（7入口）；[gui_window_paint_text.c](../../firmware-rebuild/src/gui/window/gui_window_paint_text.c)（8入口）；[window_scroll_services.c](../../firmware-rebuild/src/gui/controls/window_scroll_services.c)（10入口）。

**已有验证**：当前全量构建/fresh；历史真实三镜像AppEntry/Help/选择器/映射/时间窗口使用这些普通C路径；早期控件527夹具对照范围和限制在文档中明确。

**尚未完成**：函数编译和自身栈通过不等于任意消息、无效HWND、递归/任务IRQ总栈或所有动态回调寿命均验证。

**动态依赖**：窗口/控件回调、类表、父子链、私有DC/区域/标题、实际分配失败与回滚规则。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）；来源 `C1543-dictionary-applications-WIP-28e0401ecd8b/CHECKPOINT.json`（SHA-256 `697684407b97792c6f642659e8a0a98814e942b319b9d0f17356acf279d7f8df`；历史本地证据未随本页发布）；[control-doc](../../firmware-rebuild/GUI_CONTROL_RECOVERY.md)。

### 基本控件公共注册／状态

基本控件注册和公共状态支持。

**已选源码**：[basic_registration.c](../../firmware-rebuild/src/gui/controls/basic_registration.c)（4入口）；[basic_state_support.c](../../firmware-rebuild/src/gui/controls/basic_state_support.c)（7入口）。

**已有验证**：当前构建/fresh；旧GUI控件测试文档列明夹具及真实按钮路径，未在本次重跑当前镜像的各控件整族业务。

**尚未完成**：不能把公共CreateWindowEx覆盖当作每类控件的全部消息都验证。

**动态依赖**：类注册记录和控件WindowProc。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；[control-doc](../../firmware-rebuild/GUI_CONTROL_RECOVERY.md)。

### 按钮／单选框

按钮几何、内容、边框/反色、单选组和主回调。

**已选源码**：[button_content.c](../../firmware-rebuild/src/gui/controls/button/button_content.c)（1入口）；[button_frames.c](../../firmware-rebuild/src/gui/controls/button/button_frames.c)（5入口）；[button_geometry.c](../../firmware-rebuild/src/gui/controls/button/button_geometry.c)（2入口）；[button_invert.c](../../firmware-rebuild/src/gui/controls/button/button_invert.c)（1入口）；[button_proc.c](../../firmware-rebuild/src/gui/controls/button/button_proc.c)（1入口）；[button_radio.c](../../firmware-rebuild/src/gui/controls/button/button_radio.c)（1入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 静态文本／图片控件

静态控件注册、绘制和主消息过程。

**已选源码**：[static_control.c](../../firmware-rebuild/src/gui/controls/static_control.c)（3入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 列表框

注册、几何、项目增删/搜索、滚动、绘制和主过程。

**已选源码**：[listbox_geometry.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_geometry.c)（4入口）；[listbox_items.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_items.c)（9入口）；[listbox_paint.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_paint.c)（1入口）；[listbox_proc.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_proc.c)（1入口）；[listbox_registration.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_registration.c)（2入口）；[listbox_scroll.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_scroll.c)（2入口）；[listbox_search.c](../../firmware-rebuild/src/gui/controls/listbox/listbox_search.c)（2入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。 词典/资源/设置自然GUI历史场景实际使用列表框，但不覆盖全部列表消息。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）。

### 单行编辑框

光标/视口、编辑支持和主回调。

**已选源码**：[edit_proc.c](../../firmware-rebuild/src/gui/controls/edit/edit_proc.c)（1入口）；[edit_viewport.c](../../firmware-rebuild/src/gui/controls/edit/edit_viewport.c)（9入口）；[gui_edit_support.c](../../firmware-rebuild/src/gui/controls/edit/gui_edit_support.c)（3入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 组合框及Edit共同注册

组合框消息/回调及共同注册、绘制辅助。

**已选源码**：[combo_edit_paint.c](../../firmware-rebuild/src/gui/controls/edit/combo_edit_paint.c)（2入口）；[combo_edit_registration.c](../../firmware-rebuild/src/gui/controls/edit/combo_edit_registration.c)（4入口）；[combobox_messages.c](../../firmware-rebuild/src/gui/controls/edit/combobox_messages.c)（1入口）；[combobox_proc.c](../../firmware-rebuild/src/gui/controls/edit/combobox_proc.c)（1入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 多行编辑控件

行管理、文字/视口、度量、导航、绘制及回调。

**已选源码**：[gui_multiedit_gdi.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_gdi.c)（2入口）；[gui_multiedit_lines.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_lines.c)（4入口）；[gui_multiedit_metrics.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_metrics.c)（6入口）；[gui_multiedit_navigation.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_navigation.c)（5入口）；[gui_multiedit_paint.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_paint.c)（2入口）；[gui_multiedit_proc.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_proc.c)（1入口）；[gui_multiedit_text.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_text.c)（1入口）；[gui_multiedit_viewport.c](../../firmware-rebuild/src/gui/controls/edit/gui_multiedit_viewport.c)（3入口）。

**已有验证**：另有C1612三整镜像normal5、boundary4、large2共11组实际MultiEdit通过；legacy1000原始字节差异仍保留。当前C1741不把旧11组称为新运行。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。 原厂危险OperationRow输入受执行前守卫，未用其扩充覆盖。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）。

### 树形控件

节点、顺序索引、绘制与主过程。

**已选源码**：[gui_treeview_items.c](../../firmware-rebuild/src/gui/controls/gui_treeview_items.c)（20入口）；[gui_treeview_ordinals.c](../../firmware-rebuild/src/gui/controls/gui_treeview_ordinals.c)（4入口）；[gui_treeview_paint.c](../../firmware-rebuild/src/gui/controls/gui_treeview_paint.c)（5入口）；[gui_treeview_proc.c](../../firmware-rebuild/src/gui/controls/gui_treeview_proc.c)（1入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 工具栏

项目、绘制及主过程。

**已选源码**：[gui_toolbar_items.c](../../firmware-rebuild/src/gui/controls/gui_toolbar_items.c)（4入口）；[gui_toolbar_paint.c](../../firmware-rebuild/src/gui/controls/gui_toolbar_paint.c)（4入口）；[gui_toolbar_proc.c](../../firmware-rebuild/src/gui/controls/gui_toolbar_proc.c)（1入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 进度条

范围/状态和绘制回调。

**已选源码**：[gui_progressbar.c](../../firmware-rebuild/src/gui/controls/gui_progressbar.c)（3入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 滑块控件

原设置页使用的对象、范围/位置/刻度和滑块控件。

**已选源码**：[settings_slider_control.c](../../firmware-rebuild/src/apps/settings/settings_slider_control.c)（8入口）；[settings_slider_object.c](../../firmware-rebuild/src/apps/settings/settings_slider_object.c)（31入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 菜单／弹出菜单

菜单创建/查询、菜单栏、布局、绘制、输入与系统菜单。

**已选源码**：[gui_menu_bar.c](../../firmware-rebuild/src/gui/menu/gui_menu_bar.c)（8入口）；[gui_menu_coordinates.c](../../firmware-rebuild/src/gui/menu/gui_menu_coordinates.c)（1入口）；[gui_menu_create.c](../../firmware-rebuild/src/gui/menu/gui_menu_create.c)（11入口）；[gui_menu_paint.c](../../firmware-rebuild/src/gui/menu/gui_menu_paint.c)（3入口）；[gui_menu_popup_helpers.c](../../firmware-rebuild/src/gui/menu/gui_menu_popup_helpers.c)（9入口）；[gui_menu_popup_input.c](../../firmware-rebuild/src/gui/menu/gui_menu_popup_input.c)（6入口）；[gui_menu_popup_layout.c](../../firmware-rebuild/src/gui/menu/gui_menu_popup_layout.c)（1入口）；[gui_menu_popup_paint.c](../../firmware-rebuild/src/gui/menu/gui_menu_popup_paint.c)（2入口）；[gui_menu_query.c](../../firmware-rebuild/src/gui/menu/gui_menu_query.c)（14入口）；[gui_menu_system.c](../../firmware-rebuild/src/gui/menu/gui_menu_system.c)（1入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：真实父窗口/类、绘制/字体/内存分配、消息和回调寿命仍需按用例验证；不能把目录里存在C实现当成全功能完成。 菜单动态回调与输入过滤另受未闭合电源路径影响。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；[desktop-doc](../../firmware-rebuild/DESKTOP_RUNTIME_FS_RECOVERY.md)。

### 原生GIF解码／控件

GIF流、LZW、图像及绘制/控件过程。

**已选源码**：[gui_gif_control.c](../../firmware-rebuild/src/gui/images/gui_gif_control.c)（1入口）；[gui_gif_image.c](../../firmware-rebuild/src/gui/images/gui_gif_image.c)（1入口）；[gui_gif_lzw.c](../../firmware-rebuild/src/gui/images/gui_gif_lzw.c)（2入口）；[gui_gif_paint.c](../../firmware-rebuild/src/gui/images/gui_gif_paint.c)（1入口）；[gui_gif_stream.c](../../firmware-rebuild/src/gui/images/gui_gif_stream.c)（3入口）。

**已有验证**：当前选定入口构建、类型/自身栈及fresh检查通过；未在本次审计找到C1741该控件独立全消息运行验收收据。

**尚未完成**：这是原厂GIF功能C恢复，不等于alpha.28自定义开机GIF/图片选项已迁入C1741。

**动态依赖**：真实控件/类WindowProc、所属窗口、字体/DC/区域及输入消息。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)。

### 输入法／手写支持

拼音/键盘/字符表、输入法窗口/选择器/绘制、PEN模型/识别链。

**已选源码**：[gui_ime_characters.c](../../firmware-rebuild/src/services/ime/gui_ime_characters.c)（10入口）；[gui_ime_host.c](../../firmware-rebuild/src/services/ime/gui_ime_host.c)（3入口）；[gui_ime_keyboard.c](../../firmware-rebuild/src/services/ime/gui_ime_keyboard.c)（4入口）；[gui_ime_main.c](../../firmware-rebuild/src/services/ime/gui_ime_main.c)（1入口）；[gui_ime_open.c](../../firmware-rebuild/src/services/ime/gui_ime_open.c)（4入口）；[gui_ime_paint.c](../../firmware-rebuild/src/services/ime/gui_ime_paint.c)（1入口）；[gui_ime_render.c](../../firmware-rebuild/src/services/ime/gui_ime_render.c)（2入口）；[gui_ime_selector.c](../../firmware-rebuild/src/services/ime/gui_ime_selector.c)（1入口）；[gui_ime_state.c](../../firmware-rebuild/src/services/ime/gui_ime_state.c)（10入口）；[pen_capture.c](../../firmware-rebuild/src/services/handwriting/pen_capture.c)（5入口）；[pen_evaluator.c](../../firmware-rebuild/src/services/handwriting/pen_evaluator.c)（1入口）；[pen_features.c](../../firmware-rebuild/src/services/handwriting/pen_features.c)（1入口）；[pen_math.c](../../firmware-rebuild/src/services/handwriting/pen_math.c)（3入口）；[pen_model.c](../../firmware-rebuild/src/services/handwriting/pen_model.c)（7入口）；[pen_normalizer.c](../../firmware-rebuild/src/services/handwriting/pen_normalizer.c)（1入口）。

**已有验证**：当前构建/fresh；IME范围文档保留真实ROS任务、模型解析/字体/控件的软件域方法和异步域失败，不在本次记作物理输入全链PASS。

**尚未完成**：PEN外部测试模型、次字典字段生产、原厂无效模式/坏指针、ADC/PORT/IRQ异步域仍分开；domain1真实退出未抹去。

**动态依赖**：ROS任务/事件标志、MouseHook、PEN文件/FS/DMA、原始触摸IRQ与硬件生产者。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；[ime-scope](../../firmware-rebuild/IME_RECOVERY_SCOPE.md)。

### 系统Help窗口

系统Help主入口、窗口构造和真实回调。

**已选源码**：[gui_help.c](../../firmware-rebuild/src/gui/dialog/gui_help.c)（3入口）。

**已有验证**：当前构建/fresh通过；历史UI23包含Help关闭和嵌套Help，正常执行和像素相同，但strict raw字节门仍失败，不能称为全项验收。

**尚未完成**：未在C1741重新执行Help完整三镜像交互；历史raw失败保持。

**动态依赖**：主窗口/模态消息循环、SDK OnIdle输入、WindowProc及字体/图像资源。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）；来源 `UI23-TERMINAL-CLASSIFICATION.json`（SHA-256 `51bc0a7655436da164980c82e43c0deb2062011152b8161bbd0c783fb46a3809`；历史本地证据未随本页发布）。

### 绘图／字体／DC／区域其余C支持

其余GUI图像、压缩位图、像素/Blit/GAL、保存屏幕、字体/排版/字节边界、DC/裁剪/可见区域及画框支持。

**已选源码**：[gui_bitblt_gal.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_gal.c)（2入口）；[gui_bitblt_pixels.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_pixels.c)（6入口）；[gui_bitblt_window.c](../../firmware-rebuild/src/gui/gal/gui_bitblt_window.c)（2入口）；[gui_bitmap_compile.c](../../firmware-rebuild/src/gui/images/gui_bitmap_compile.c)（2入口）；[gui_bitmap_expand.c](../../firmware-rebuild/src/gui/images/gui_bitmap_expand.c)（6入口）；[gui_bitmap_fill.c](../../firmware-rebuild/src/gui/images/gui_bitmap_fill.c)（1入口）；[gui_bitmap_gal.c](../../firmware-rebuild/src/gui/images/gui_bitmap_gal.c)（7入口）；[gui_bitmap_memory.c](../../firmware-rebuild/src/gui/images/gui_bitmap_memory.c)（5入口）；[gui_bitmap_part.c](../../firmware-rebuild/src/gui/images/gui_bitmap_part.c)（2入口）；[gui_block_pool.c](../../firmware-rebuild/src/gui/core/gui_block_pool.c)（2入口）；[gui_caption_pool.c](../../firmware-rebuild/src/gui/core/gui_caption_pool.c)（4入口）；[gui_caret_lifecycle.c](../../firmware-rebuild/src/gui/window/gui_caret_lifecycle.c)（4入口）；[gui_caret_resize.c](../../firmware-rebuild/src/gui/window/gui_caret_resize.c)（2入口）；[gui_caret_visual.c](../../firmware-rebuild/src/gui/window/gui_caret_visual.c)（3入口）；[gui_clip_regions.c](../../firmware-rebuild/src/gui/graphics/gui_clip_regions.c)（13入口）；[gui_dc_clip_selection.c](../../firmware-rebuild/src/gui/graphics/gui_dc_clip_selection.c)（2入口）；[gui_dc_lifecycle.c](../../firmware-rebuild/src/gui/graphics/gui_dc_lifecycle.c)（22入口）；[gui_display_transfer.c](../../firmware-rebuild/src/gui/gal/gui_display_transfer.c)（1入口）；[gui_fb2_remaining.c](../../firmware-rebuild/src/gui/gal/gui_fb2_remaining.c)（10入口）；[gui_fillbox.c](../../firmware-rebuild/src/gui/gal/gui_fillbox.c)（1入口）；[gui_font_match.c](../../firmware-rebuild/src/gui/text/gui_font_match.c)（4入口）；[gui_font_numbers.c](../../firmware-rebuild/src/gui/text/gui_font_numbers.c)（3入口）；[gui_font_objects.c](../../firmware-rebuild/src/gui/text/gui_font_objects.c)（5入口）；[gui_font_parse.c](../../firmware-rebuild/src/gui/text/gui_font_parse.c)（12入口）；[gui_font_registry.c](../../firmware-rebuild/src/gui/text/gui_font_registry.c)（2入口）；[gui_frames.c](../../firmware-rebuild/src/gui/graphics/gui_frames.c)（7入口）；[gui_gal_color.c](../../firmware-rebuild/src/gui/gal/gui_gal_color.c)（5入口）；[gui_gal_drawing.c](../../firmware-rebuild/src/gui/gal/gui_gal_drawing.c)（5入口）；[gui_gal_properties.c](../../firmware-rebuild/src/gui/gal/gui_gal_properties.c)（3入口）；[gui_gal_transfer.c](../../firmware-rebuild/src/gui/gal/gui_gal_transfer.c)（9入口）；[gui_gc_clipping.c](../../firmware-rebuild/src/gui/graphics/gui_gc_clipping.c)（3入口）；[gui_gc_lifecycle.c](../../firmware-rebuild/src/gui/graphics/gui_gc_lifecycle.c)（13入口）；[gui_gc_lines.c](../../firmware-rebuild/src/gui/graphics/gui_gc_lines.c)（4入口）；[gui_gc_palette.c](../../firmware-rebuild/src/gui/graphics/gui_gc_palette.c)（1入口）；[gui_gdi_outlines.c](../../firmware-rebuild/src/gui/graphics/gui_gdi_outlines.c)（4入口）；[gui_gdi_pixel.c](../../firmware-rebuild/src/gui/graphics/gui_gdi_pixel.c)（5入口）；[gui_hw_copy.c](../../firmware-rebuild/src/gui/gal/gui_hw_copy.c)（1入口）；[gui_icon_draw.c](../../firmware-rebuild/src/gui/images/gui_icon_draw.c)（1入口）；[gui_image_area.c](../../firmware-rebuild/src/gui/images/gui_image_area.c)（2入口）；[gui_image_format.c](../../firmware-rebuild/src/gui/images/gui_image_format.c)（1入口）；[gui_mapping_points.c](../../firmware-rebuild/src/gui/graphics/gui_mapping_points.c)（4入口）；[gui_messagebox.c](../../firmware-rebuild/src/gui/dialog/gui_messagebox.c)（1入口）；[gui_messagebox_geometry.c](../../firmware-rebuild/src/gui/dialog/gui_messagebox_geometry.c)（1入口）；[gui_messagebox_hook.c](../../firmware-rebuild/src/gui/dialog/gui_messagebox_hook.c)（2入口）；[gui_messagebox_proc.c](../../firmware-rebuild/src/gui/dialog/gui_messagebox_proc.c)（1入口）；[gui_messagebox_support.c](../../firmware-rebuild/src/gui/dialog/gui_messagebox_support.c)（8入口）；[gui_packed_operations.c](../../firmware-rebuild/src/gui/gal/gui_packed_operations.c)（3入口）；[gui_packed_rows.c](../../firmware-rebuild/src/gui/gal/gui_packed_rows.c)（6入口）；[gui_paint_invalidation.c](../../firmware-rebuild/src/gui/window/gui_paint_invalidation.c)（10入口）；[gui_raster_pixel.c](../../firmware-rebuild/src/gui/gal/gui_raster_pixel.c)（10入口）；[gui_rect_reverse.c](../../firmware-rebuild/src/gui/graphics/gui_rect_reverse.c)（1入口）；[gui_rectangles.c](../../firmware-rebuild/src/gui/graphics/gui_rectangles.c)（16入口）；[gui_saved_box.c](../../firmware-rebuild/src/gui/gal/gui_saved_box.c)（2入口）；[gui_screen_restore.c](../../firmware-rebuild/src/gui/gal/gui_screen_restore.c)（2入口）；[gui_screen_save.c](../../firmware-rebuild/src/gui/gal/gui_screen_save.c)（1入口）；[gui_system_charset.c](../../firmware-rebuild/src/gui/text/gui_system_charset.c)（1入口）；[gui_system_font_metrics.c](../../firmware-rebuild/src/gui/text/gui_system_font_metrics.c)（2入口）；[gui_system_screen_stack.c](../../firmware-rebuild/src/gui/gal/gui_system_screen_stack.c)（4入口）；[gui_system_tabbed_text.c](../../firmware-rebuild/src/gui/text/gui_system_tabbed_text.c)（2入口）；[gui_text_byte_boundary.c](../../firmware-rebuild/src/gui/text/gui_text_byte_boundary.c)（1入口）；[gui_text_charset.c](../../firmware-rebuild/src/gui/text/gui_text_charset.c)（9入口）；[gui_text_core.c](../../firmware-rebuild/src/gui/text/gui_text_core.c)（7入口）；[gui_text_draw.c](../../firmware-rebuild/src/gui/text/gui_text_draw.c)（5入口）；[gui_text_raw_font.c](../../firmware-rebuild/src/gui/text/gui_text_raw_font.c)（9入口）；[gui_text_word_charset.c](../../firmware-rebuild/src/gui/text/gui_text_word_charset.c)（8入口）；[gui_visible_regions.c](../../firmware-rebuild/src/gui/graphics/gui_visible_regions.c)（10入口）。

**已有验证**：当前构建/fresh；C1612映射24及UI23有像素和DMA观察记录，UI23严格raw门仍失败。这里只列已选源码范围，不把软件图形测试升格硬件时序。

**尚未完成**：任意像素边界、负坐标、原厂危险宽度/行缓存域、DMA/MMIO/IRQ并发和外部资源完整性仍须单独界定。

**动态依赖**：FontOps/GAL/GC动态方法、实际C数据表和图像资源、硬件DMA/IRQ、DC/窗口生命周期。

**当前生产对象仍直接调用的profile导入**：`native_gui_boot_DisplayTransfer` → `0x74`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）；来源 `UI23-TERMINAL-CLASSIFICATION.json`（SHA-256 `51bc0a7655436da164980c82e43c0deb2062011152b8161bbd0c783fb46a3809`；历史本地证据未随本页发布）。

### 原厂资源管理器

目录遍历/列表、选择、文件复制、剪贴板暂存/粘贴、递归删除/删除选择、文件计数、导航、属性、重命名窗口、共享状态及主过程。

**已选源码**：[resource_directory_walk.c](../../firmware-rebuild/src/apps/explorer/resource_directory_walk.c)（2入口）；[resource_filecopy.c](../../firmware-rebuild/src/apps/explorer/resource_filecopy.c)（1入口）；[resource_lists.c](../../firmware-rebuild/src/apps/explorer/resource_lists.c)（5入口）；[resource_main.c](../../firmware-rebuild/src/apps/explorer/resource_main.c)（4入口）；[resource_paste.c](../../firmware-rebuild/src/apps/explorer/resource_paste.c)（1入口）；[resource_properties.c](../../firmware-rebuild/src/apps/explorer/resource_properties.c)（1入口）；[resource_rename_window.c](../../firmware-rebuild/src/apps/explorer/resource_rename_window.c)（1入口）；[resource_selection.c](../../firmware-rebuild/src/apps/explorer/resource_selection.c)（3入口）；[resource_shared_state.c](../../firmware-rebuild/src/apps/explorer/resource_shared_state.c)（5入口）；[resource_windows.c](../../firmware-rebuild/src/apps/explorer/resource_windows.c)（9入口）。

**已有验证**：当前原厂资源管理入口和相关C组已编译/移址/fresh；C1716有真实RAM-NAND格式化/挂载/CRUD与Classifier作用域运行证据，但它不是Explorer GUI整体验收。

**尚未完成**：当前未宣称资源管理GUI所有按钮、跨盘/SD/USB及失败回滚均通过。alpha.28的新建文件夹/系统目录开放/XP样式等增强尚未统一迁移。

**动态依赖**：真实FS/介质、树/列表/菜单/对话框、窗口消息、动态AppEntry及拷贝完成/取消寿命。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `next-core1716-integration/FRESH-FS-RETENTION-r3.json`（SHA-256 `aa33edcb492e57946f1c2623f107c117833ebe6cd64b739bc850cab24fce54b2`；历史本地证据未随本页发布）。

### 系统文件选择框

主入口、构造窗口、路径拆分、扫描、指针/选择处理。

**已选源码**：[file_dialog_main.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_main.c)（1入口）；[file_dialog_paths.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_paths.c)（15入口）；[file_dialog_pointer.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_pointer.c)（1入口）；[file_dialog_scan.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_scan.c)（1入口）；[file_dialog_selection.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_selection.c)（2入口）；[file_dialog_windows.c](../../firmware-rebuild/src/apps/file_dialog/file_dialog_windows.c)（5入口）。

**已有验证**：当前构建/fresh；旧自然GUI在AppEntry/设置/文件路径场景使用过相关层次，但未在本次重做C1741全部FileDialog交互。

**尚未完成**：旧alpha Debug Esc投递修复属于增强线；不能据此认为原厂C分支已具备Debug客户端触摸/文件传输。

**动态依赖**：文件系统目录/路径、列表控件、窗口焦点/退出键、文件过滤和资源寿命。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `C1543-dictionary-applications-WIP-28e0401ecd8b/CHECKPOINT.json`（SHA-256 `697684407b97792c6f642659e8a0a98814e942b319b9d0f17356acf279d7f8df`；历史本地证据未随本页发布）。

### 系统设置与配置持久化

原厂设置主窗口、选项/辅助、配置、启用标志和持久化；滑块另列控件行。

**已选源码**：[settings_config.c](../../firmware-rebuild/src/apps/settings/settings_config.c)（21入口）；[settings_enabled_flags.c](../../firmware-rebuild/src/apps/settings/settings_enabled_flags.c)（4入口）；[settings_option_helpers.c](../../firmware-rebuild/src/apps/settings/settings_option_helpers.c)（4入口）；[settings_options.c](../../firmware-rebuild/src/apps/settings/settings_options.c)（1入口）；[settings_persistence.c](../../firmware-rebuild/src/apps/settings/settings_persistence.c)（6入口）；[system_settings_main.c](../../firmware-rebuild/src/apps/settings/system_settings_main.c)（5入口）。

**已有验证**：当前构建/fresh；历史时间/Alarm自然GUI为明确软件域证据，不替代C1741所有设置项与掉电保存验证。

**尚未完成**：settings_backend_092ca校准/屏幕动作普通边界仍导入；XP主题/桌面背景、开机图/音乐、Git tag版本号/机型名等增强未纳入这份原厂C底座。

**动态依赖**：Slider/消息框/文件选择、RTC/FS写入/关机掉电，以及未闭合校准后端。

**当前生产对象仍直接调用的profile导入**：`settings_backend_092ca` → `0x20092ca`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `status1725-gui-runtime-preparation/GUI-RUNTIME-PLAN.json`（SHA-256 `0f190b1d62b96a4e38f23dd34eaac177582a7c1a43c24a7b3bd2da8738baa6c2`；历史本地证据未随本页发布）。

### 时间设置／闹钟服务

时间设置应用与窗口、状态/输入/绘制/日历；Alarm日历/选择和文件服务。

**已选源码**：[alarm_calendar.c](../../firmware-rebuild/src/services/power/alarm_calendar.c)（3入口）；[alarm_file_service.c](../../firmware-rebuild/src/services/power/alarm_file_service.c)（6入口）；[alarm_select.c](../../firmware-rebuild/src/services/power/alarm_select.c)（1入口）；[time_application.c](../../firmware-rebuild/src/apps/time/time_application.c)（1入口）；[time_calendar.c](../../firmware-rebuild/src/apps/time/time_calendar.c)（2入口）；[time_input.c](../../firmware-rebuild/src/apps/time/time_input.c)（13入口）；[time_paint.c](../../firmware-rebuild/src/apps/time/time_paint.c)（5入口）；[time_state.c](../../firmware-rebuild/src/apps/time/time_state.c)（15入口）；[time_windows.c](../../firmware-rebuild/src/apps/time/time_windows.c)（4入口）。

**已有验证**：当前构建/fresh；既有Alarm209中的自然Time提交使用真实GUI/FS/RTC普通代码，测试方法在保留源码中可核；本次未重新运行该族，不将C1741编译当作其新运行PASS。

**尚未完成**：BeginAlarm240等电源/闹铃触发链尚有封稿未合入；拔电池后触摸校准保持、物理RTC/声卡及关机行为不由该编译结果证明。

**动态依赖**：RTC MMIO/FS、真实GUI时钟任务、闹铃记录与播放/音频供应者。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；[alarm-harness](../../firmware-rebuild/tools/alarm_actual_gui_commit.py)。

### 内置词典／搜索／词典服务

10词典AppEntry与搜索、共同窗口/控制器、源选择器、配置/历史/外部源、Open/Configure/Count/Classify方法与资源服务。

**已选源码**：[dictionary_application.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_application.c)（5入口）；[dictionary_classifier.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_classifier.c)（2入口）；[dictionary_classifier_builtin.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_classifier_builtin.c)（10入口）；[dictionary_configuration.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_configuration.c)（3入口）；[dictionary_configure_methods.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_configure_methods.c)（10入口）；[dictionary_count_methods.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_count_methods.c)（4入口）；[dictionary_count_remainder.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_count_remainder.c)（7入口）；[dictionary_dialog.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_dialog.c)（3入口）；[dictionary_external_source.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_external_source.c)（4入口）；[dictionary_history_storage.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_history_storage.c)（5入口）；[dictionary_key_list.c](../../firmware-rebuild/src/apps/dictionary/view/dictionary_key_list.c)（4入口）；[dictionary_open_methods.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_open_methods.c)（11入口）；[dictionary_query_controllers.c](../../firmware-rebuild/src/apps/dictionary/search/dictionary_query_controllers.c)（3入口）；[dictionary_query_lookup.c](../../firmware-rebuild/src/apps/dictionary/search/dictionary_query_lookup.c)（1入口）；[dictionary_query_text.c](../../firmware-rebuild/src/apps/dictionary/search/dictionary_query_text.c)（7入口）；[dictionary_search_application.c](../../firmware-rebuild/src/apps/dictionary/search/dictionary_search_application.c)（12入口）；[dictionary_search_rows.c](../../firmware-rebuild/src/apps/dictionary/search/dictionary_search_rows.c)（1入口）；[dictionary_snapshot.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_snapshot.c)（2入口）；[dictionary_source_control.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_source_control.c)（2入口）；[dictionary_source_dispatch.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_source_dispatch.c)（1入口）；[dictionary_source_selector.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_source_selector.c)（3入口）；[dictionary_state_services.c](../../firmware-rebuild/src/apps/dictionary/core/dictionary_state_services.c)（11入口）；[dictionary_view_support.c](../../firmware-rebuild/src/apps/dictionary/view/dictionary_view_support.c)（3入口）。

**已有验证**：C1543有17新入口33实际场景；C1612三整镜像parent138及Help/选择器23正常执行/像素一致，后者严格内部字节比较失败；C1716另有真实FS/Classify49+基础12域。当前五固定表和方法门、构建/fresh通过。

**尚未完成**：成功查词/正文/结果/历史全部交互尚未验收；多个query/Viewer/SearchSelection普通imports仍保留。下载词典AppEntry仍未进15个C AppEntry字段。

**动态依赖**：PFUN、窗口/列表、实际词典文件与十方法表、短读/未产出字段、剩余业务供应者。

**当前生产对象仍直接调用的profile导入**：`dictionary_query_ApplyListAction` → `0x204adaa`；`dictionary_query_DeleteHistory` → `0x204adaa`；`dictionary_query_RunDetail` → `0x20484e0`；`dictionary_query_RunSearchSelection` → `0x204c05e`；`dictionary_query_RunSearchView` → `0x2044750`；`dictionary_query_RunViewer` → `0x20484e0`；`dictionary_query_SelectResult` → `0x204efa8`。这是实际`.o`重定位的直接边，不是完整传递调用图。

**证据**：[current-whole](../validation/C1741_UNIFIED_BUILD.json)；[current-fresh](../validation/C1741_FROZEN_FRESH.json)；来源 `C1543-dictionary-applications-WIP-28e0401ecd8b/CHECKPOINT.json`（SHA-256 `697684407b97792c6f642659e8a0a98814e942b319b9d0f17356acf279d7f8df`；历史本地证据未随本页发布）；来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）；来源 `UI23-TERMINAL-CLASSIFICATION.json`（SHA-256 `51bc0a7655436da164980c82e43c0deb2062011152b8161bbd0c783fb46a3809`；历史本地证据未随本页发布）；来源 `next-core1716-integration/FRESH-FS-RETENTION-r3.json`（SHA-256 `aa33edcb492e57946f1c2623f107c117833ebe6cd64b739bc850cab24fce54b2`；历史本地证据未随本页发布）。

## 内置应用入口：15个C字段不等于15个完整应用

原始注册表有19项，当前固定PFUN字段中15项发往选定C。词典AppEntry恢复不等于字典引擎/词典数据的成功查词全链。

| 注册项 | 原入口 | C PFUN字段 |
| --- | --- | --- |
| `native_longman_contemporary` | `0x20477e6` | 已改为 `native_longman_contemporary` |
| `native_longman_bilingual` | `0x20477fe` | 已改为 `native_longman_bilingual` |
| `native_longman_100k` | `0x2047816` | 已改为 `native_longman_100k` |
| `native_new_english_chinese` | `0x204782e` | 已改为 `native_new_english_chinese` |
| `native_modern_chinese` | `0x2047846` | 已改为 `native_modern_chinese` |
| `native_idiom_dictionary` | `0x204785e` | 已改为 `native_idiom_dictionary` |
| `native_phrase_dictionary` | `0x2047876` | 已改为 `native_phrase_dictionary` |
| `native_new_words` | `0x204788e` | 已改为 `native_new_words` |
| `native_modern_chinese_english` | `0x20478a6` | 已改为 `native_modern_chinese_english` |
| `native_classical_chinese` | `0x20478be` | 已改为 `native_classical_chinese` |
| `native_search_engine` | `0x20477d6` | 已改为 `native_search_engine` |
| `native_download_dictionary` | `0x2057ac4` | 未纳入该C AppEntry字段 |
| `native_mp3` | `0x206ff54` | 未纳入该C AppEntry字段 |
| `native_system_settings` | `0x205fae6` | 已改为 `native_settings_RunMain` |
| `native_user_manager` | `0x2063f92` | 未纳入该C AppEntry字段 |
| `native_resource_manager` | `0x206e018` | 已改为 `native_resource_manager` |
| `native_time_setup` | `0x206b0fa` | 已改为 `native_time_settings` |
| `native_usb_disk` | `0x2043408` | 已改为 `native_usb_disk` |
| `native_format` | `0x2042904` | 未纳入该C AppEntry字段 |

下载词典、MP3、用户管理、格式化应用入口这4项仍未纳入该15字段。即使底层FS格式化或部分音频codec已有C，也不能视为对应UI程序全部恢复。同步录音、全文翻译等外部BDA/其他程序不能从这个19项注册表自动推导已恢复；外部BDA也不应混入原内核入口覆盖数。

## 严格真实GUI启动前置：暂停时仍未闭合

原厂GUI任务 `203863E..2038968` 的188条指令会真实生产屏幕宽高160/240；不能只把前缀几条摘成C或由宿主写数值冒充整个producer。该完整任务本体尚未完成C封稿/纳入profile。其36个唯一直接callee中18个已选、18个普通callee仍OPEN：

| 原入口 | 已知原名 | 原指令条数 |
| --- | --- | ---: |
| `0x2008332` | 未定名普通供应者 | 14 |
| `0x205e89a` | `native_gui_unknown_slot_744` | 2 |
| `0x203f728` | 未定名普通供应者 | 22 |
| `0x2005130` | 未定名普通供应者 | 10 |
| `0x2008412` | `native_backlight_init` | 7 |
| `0x20675f8` | 未定名普通供应者 | 71 |
| `0x20678c8` | 未定名普通供应者 | 64 |
| `0x20680b8` | `native_gui_unknown_slot_74c` | 411 |
| `0x200867c` | 未定名普通供应者 | 54 |
| `0x2006d8c` | 未定名普通供应者 | 80 |
| `0x2005160` | 未定名普通供应者 | 18 |
| `0x2004794` | `native_gui_unknown_slot_574` | 100 |
| `0x2008f86` | 未定名普通供应者 | 5 |
| `0x20625d4` | 未定名普通供应者 | 9 |
| `0x20571a2` | 未定名普通供应者 | 15 |
| `0x206360e` | 未定名普通供应者 | 77 |
| `0x2042522` | 未定名普通供应者 | 8 |
| `0x2040a48` | 未定名普通供应者 | 31 |

模式0的真正producer `203F83C..203F846` 已完成独立3指令小稿，但未纳入C1741。Data1原始值的宽高为0、模式为1；直接写160/240、模式0、合成current task或补两个sem记录不满足新严格前置。

需要的真实路径是：各镜像初始化数据producer → ROS sys_ini/vcre_tsk/sta_tsk/sys_sta真实测试任务与上下文 → 真实尺寸/模式producer → InitGUI六阶段、字体/类/DC/桌面/队列/输入 → 应用自有SDK窗口和有限OnIdle投递输入 → 真实Status/Clock消息/绘制/退出。应用自有callback只能供应测试输入，不能替代系统producer或普通callee返回。

旧Alarm209/UI23明确给定的GUI/ROS/显示输入域仍保留其原有结论；发现更严格的启动前置缺口不等于否定那些限定域证据。新计划的10个用例域目前只是计划，未执行VM，不是循环热跑。详见 来源 `status1725-gui-runtime-preparation/GUI-RUNTIME-PLAN.json`（SHA-256 `0f190b1d62b96a4e38f23dd34eaac177582a7c1a43c24a7b3bd2da8738baa6c2`；历史本地证据未随本页发布）。

## 已封存但未合入的相关稿件

下表按当前C1741 profile交叉核对；Status1303、Clock3、MainCtor2、PowerStatus2和Codec16虽然旧DELIVERY还标静态草稿，已在后继C1725/C1741纳入，不能重复记为未合入。Tone r1有实际IMM6地址误释，已明确拒绝，不能作有效草稿。

- 来源 `status-normal-mode-producer-draft/DELIVERY.json`（SHA-256 `84289791f670f46d23d29e426edfbf4e20db413cb1a1639d692623edbb50c727`；历史本地证据未随本页发布）：`SEALED_NORMAL_STATUS_MODE3_FULL_C_STATIC_ONLY_NOT_SELECTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power4-closed-variant/DELIVERY.json`（SHA-256 `919751e2113e5ef8558914110a0ba8a6bf8e1d013f404e62082c01e85f74d13f`；历史本地证据未随本页发布）：`FROZEN_CLOSED4_SOURCE_VARIANT_STATIC_NOT_INTEGRATED_NOT_RUNTIME_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-key-sampler-draft/DELIVERY.json`（SHA-256 `8e55132a5d5a6c2748bbaec5bd68bca8ebbba0c16c722a3e86806250ecd4c7ac`；历史本地证据未随本页发布）：`FROZEN_POWER_KEYS1_38_ORIGINAL_INSTRUCTIONS_STATIC_C_NOT_INTEGRATED_NOT_RUNTIME_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-key-tone-r2-draft/DELIVERY.json`（SHA-256 `d5c945e8fa19e501c4385674a8c80075cf27a954be0c4518874e60b8997b914d`；历史本地证据未随本页发布）：`FROZEN_R2_TONE4_MMIO_IMM6_CORRECTED_R1_REJECTED_CPU_CANDIDATE_UNSELECTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-process-keys-draft/DELIVERY.json`（SHA-256 `7ed980153af6eea6049ccc4a6e1c58a0222e39129d0fdafd9346b31352cd3125`；历史本地证据未随本页发布）：`FROZEN_PROCESS_KEYS147_PLUS_SMALL3_182_ORIGINAL_INSTRUCTIONS_STATIC_C_OPEN_NOT_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-open-current-media-draft/DELIVERY.json`（SHA-256 `69d4bcc57af5fc6d73cdafe2ccbc69368b0cb9c5c25da1e8b32f35da4439ef47`；历史本地证据未随本页发布）：`FROZEN_OPEN_MEDIA136_PLUS_LOWERCASE24_LYRIC28_188_INSTRUCTIONS_STATIC_C_ORDINARY_DEPENDENCIES_OPEN`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-stop-alarm-audio-draft/DELIVERY.json`（SHA-256 `9a968d0be1682b63a22c7177854d2df67d9bc20a29257cd3233c556b3218cabd`；历史本地证据未随本页发布）：`FROZEN_STOP_ALARM1_9_ORIGINAL_INSTRUCTIONS_C_BODY_TWO_ORDINARY_AUDIO_PROVIDERS_OPEN`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `power-begin-alarm-draft/DELIVERY.json`（SHA-256 `eddaf6d502a81c64a43fb13d5fe38f616bd002858fec82cbb16871a58259c6b1`；历史本地证据未随本页发布）：`SEALED_BEGIN_ALARM1_COMPLETE_C_BODY_STATIC_ONLY_OPEN_NORMAL_CLOSURE_NOT_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `gui-event-power-draft/DELIVERY.json`（SHA-256 `47b16470f36da3075ea3a403340f4162df84e80cf8718e91d80a2b1b00e40985`；历史本地证据未随本页发布）：`FROZEN_GUI_EVENT_POWER4_PLUS_NECESSARY_ADC3_COMPLETE_SOURCE_STATIC_NOT_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `audio-open-draft/DELIVERY.json`（SHA-256 `5d5875d9949772483d2f8cd5b128d304480e41433a16a1c1680595a7d8e1fbb6`；历史本地证据未随本页发布）：`SEALED_LOCAL_COMPLETE_OPEN408_C_BODY_STATIC_DRAFT_NOT_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。
- 来源 `audio-open-suppliers-draft/DELIVERY.json`（SHA-256 `6b3d274e7508dcfd2af76895fe32897975f6f910924047d1692b0a24091edf4e`；历史本地证据未随本页发布）：`SEALED_LOCAL_COMPLETE_GATE27_DETECTOR105_ORDINARY_C_STATIC_NOT_ACCEPTED`。未纳入当前C1741；相应普通依赖/CPU原子性/动态生命周期限制按该稿合同保持。

GUI task188与18供应者的工作保持未完成、暂停。其他代理新开的20680B8等稿件不因本次状态审计而继续恢复；未封未合入部分不得算作已完成。

## 精确证据索引

- **current-whole**：[UNIFIED-BUILD-r1.json](../validation/C1741_UNIFIED_BUILD.json)。C1741 main/moved + typed/own-stack/metadata/ROS/Open/Count八检查；不是全部UI运行。
- **current-fresh**：[fresh-verification.json](../validation/C1741_FROZEN_FRESH.json)。1276文件从ZIP新目录构建，806产品逐名/大小/SHA相同，358 C对象/布局；非新增FS/GUI业务运行。
- **historical-ui**：来源 `FULL-RUNTIME-FRESH-RETAINED.json`（SHA-256 `bc301eeb12bfdb69ef61c49723a71dd26bf41156eafa7b118af917aae9b6aeac`；历史本地证据未随本页发布）。历史C1612作用域；不能称C1741逐控件全回归。
  归档：来源 `C1612-UI-WIP-source-r2-e27b5424b58b/C1612-whole-runtime-fresh-and-ECC-evidence-NOT_PUBLIC-r2.zip`（SHA-256 `27befb7f6dfad5d470ad79be91445a56063ca67b08165fccecb894803b970f07`；历史本地证据未随本页发布）；成员：`fresh-parent138/validation.json`、`fresh-mapping24/raw-field-call-reports.json`、`fresh-mapping24/whole-images-after.json`、`observed-UI23/validation.json`。
- **raw-ui-fail**：来源 `UI23-TERMINAL-CLASSIFICATION.json`（SHA-256 `51bc0a7655436da164980c82e43c0deb2062011152b8161bbd0c783fb46a3809`；历史本地证据未随本页发布）。23场景正常执行/像素相同；strict raw及旧projection终态FAIL，独立65 typed identity不是抹掉raw失败。
- **loader1451**：来源 `C1451-unified-source-36945790e315/DELIVERY.json`（SHA-256 `45ffb58ecdfee5192c91699e63921a02bc15049d41484cb4a419c5141865b476`；历史本地证据未随本页发布）。历史C1451，旧夹具/真实堆迁移域须分开。
  归档：来源 `C1451-unified-source-36945790e315/C1451-unified-evidence.zip`（SHA-256 `6411ae91041417602fbf1f1e956edaafcea4b68e4c5d64b4188af3b0bf585c49`；历史本地证据未随本页发布）；成员：`fresh/unified-fresh-loader-r1/test_runtime_launcher_flow/exercise/exercise-validation.json`、`fresh/unified-fresh-loader-r1/test_runtime_launcher_flow/exercise_real_FS/exercise-validation.json`、`fresh/unified-fresh252-r1/test_runtime_gui_event/exercise_natural/exercise-validation.json`。
- **apps1543**：来源 `C1543-dictionary-applications-WIP-28e0401ecd8b/CHECKPOINT.json`（SHA-256 `697684407b97792c6f642659e8a0a98814e942b319b9d0f17356acf279d7f8df`；历史本地证据未随本页发布）。C1543 33场景；后续138与UI23见历史C1612；不含成功查词全流程。
  归档：来源 `C1543-dictionary-applications-WIP-28e0401ecd8b/C1543-dictionary-applications-evidence-NOT_PUBLIC.zip`（SHA-256 `a22fa608bbb8bac5fae98d554563f75567580ea8aa8fe0f596a557490115cb78`；历史本地证据未随本页发布）；成员：。
- **fs1716**：来源 `next-core1716-integration/FRESH-FS-RETENTION-r3.json`（SHA-256 `aa33edcb492e57946f1c2623f107c117833ebe6cd64b739bc850cab24fce54b2`；历史本地证据未随本页发布）。历史C1716，实际RAM NAND/FS61个域和callback/entry观察；非资源管理GUI全功能验收。
- **status-static**：来源 `next-core1725-integration/CALLBACK-AND-CLOSURE-GATES.json`（SHA-256 `f54ce583801b9326b05fa13fe28e824ea6669d6d1d7b9cd25663c66aa410939f`；历史本地证据未随本页发布）。Status9静态/实际对象闭合；最终C1741 ELF proof见build/system-linked及system-moved/system-C-build-validation.json。
- **status-plan**：来源 `status1725-gui-runtime-preparation/GUI-RUNTIME-PLAN.json`（SHA-256 `0f190b1d62b96a4e38f23dd34eaac177582a7c1a43c24a7b3bd2da8738baa6c2`；历史本地证据未随本页发布）。10个计划域，strict producer链尚缺；不是运行报告。
- **ime-scope**：[IME_RECOVERY_SCOPE.md](../../firmware-rebuild/IME_RECOVERY_SCOPE.md)。软件域/异步域/外部PEN模型边界说明；本审计不宣称当前C1741物理IRQ验收。
- **control-doc**：[GUI_CONTROL_RECOVERY.md](../../firmware-rebuild/GUI_CONTROL_RECOVERY.md)。历史527夹具对照及真实原生button调用的方法与限制；不是C1741新运行收据。
- **desktop-doc**：[DESKTOP_RUNTIME_FS_RECOVERY.md](../../firmware-rebuild/DESKTOP_RUNTIME_FS_RECOVERY.md)。历史桌面族/运行库文档；当前状态由profile和当前receipts决定。
- **alarm-harness**：[alarm_actual_gui_commit.py](../../firmware-rebuild/tools/alarm_actual_gui_commit.py)。现存真实Time→Alarm→FS/RTC测试方法；单有脚本不等于当前镜像已执行。

本次文档审计未重做所有历史ZIP记录审查，也未重新运行测试；发布目录的后续构建或运行验证另以 [PUBLICATION_VALIDATION.json](../PUBLICATION_VALIDATION.json) 为准。当前冻结源码和已有终态收据优先于旧阶段文档中的“尚未恢复”或“已通过”叙述。全系统纯C正常路径、全部动态闭包、任务/IRQ总栈、9288S/V600真机与新增功能统一迁移仍未完成。
