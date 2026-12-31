# 9288S 源码导航

每个模块的 C 文件与配套头文件放在一起。下表只统计各目录直属文件，子目录单独计算。

## 从功能定位

| 要改的功能 | 建议先看 |
| --- | --- |
| 开机与桌面 | [启动](boot/system_bootstrap.c) → [GUI 任务](boot/gui_boot_task.c) → [桌面消息](shell/desktop/desktop_proc.c) |
| 开始菜单与应用入口 | [开始菜单](shell/launcher/launcher_start_menu.c)、[内置应用表](kernel/abi/native_registry.c)、[课程表](kernel/abi/native_course_registry.c) |
| USB 连接 | [USB 窗口](apps/usb/stock_usb_application.c)、[连接面板](apps/usb/launcher_usb_panel.c)、[控制器](drivers/usb/usb_controller_lifecycle.c)、[端点 0](drivers/usb/usb_ep0.c) |
| 按钮和字体 | [按钮消息](gui/controls/button/button_proc.c)、[按钮绘制](gui/controls/button/button_content.c)、[文本绘制](gui/text/gui_text_draw.c) |
| 背光和待机 | [背光操作](drivers/display/backlight.c)、[电源策略](services/power/gui_power_dispatch.c)、[唤醒](drivers/power/launcher_iram_wake.c) |
| 资源管理与文件选择 | [资源管理器](apps/explorer/resource_main.c)、[文件选择框](apps/file_dialog/file_dialog_main.c)、[目录遍历](filesystem/fat/fs_directory_iteration.c) |
| 后台任务 | [任务调度](kernel/ros/ros_scheduler.c)、[任务控制](kernel/ros/ros_task_control.c)、[同步与等待](kernel/ros/ros_wait.c) |

## 查找与编译

从仓库根目录运行以下命令。查地址时使用原厂地址，匹配范围包含起始地址、不含结束地址。

~~~powershell
python -B firmware-rebuild/tools/modules.py
python -B firmware-rebuild/tools/modules.py --find shell/desktop
python -B firmware-rebuild/tools/modules.py --find native_gui_desktop_proc
python -B firmware-rebuild/tools/modules.py --find 0x2036518
python -B firmware-rebuild/tools/modules.py --check
python -B firmware-rebuild/tests/test_source_modules.py
~~~

- 文件可以在模块间移动。保留文件名时，配置中的源文件名、链接顺序和目标文件名不变。构建会重新解析目录，禁止仅大小写不同的重名、符号链接和目录联接。
- 现有头文件继续使用文件名引用。新头文件放在所属模块即可。离线开发构建使用临时 Clang 头文件映射，映射只包含路径。原厂对照构建和部分历史检查工具按需创建平铺副本，进程结束时清理。
- 新增或删除 C 编译单元还需要同步更新构建清单与链接布局。漏编或缺失的文件会被拒绝。修改实现后使用[离线开发构建](../PORTABLE-BUILD.md)。完整复现时按[构建说明](../../docs/BUILDING.md)准备依赖并执行 `python -B build-recovery.py`。
- `development.json` 的 `source_inventory.origins` 记录每个目标文件对应的来源。八份私有数据声明与一个构建时生成的 API 表不计入本目录的 599 个 C 文件。
- 原厂入口数量仅用于定位。编译和入口清单都不能替代硬件验证。[开发说明](../../README.md)

## 模块目录

### C33 体系结构

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [arch/c33](arch/c33/) | C33 中断入口、寄存器和异常处理 | [fault_entries.c](arch/c33/fault_entries.c) | 5 | 8 | 14 |

### 系统启动

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [boot](boot/) | 时钟与内存初始化、启动记录和重启 | [system_bootstrap.c](boot/system_bootstrap.c) | 12 | 9 | 38 |

### 内核与服务接口

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [kernel/ros](kernel/ros/) | ROS 任务调度、同步、消息与中断 | [ros_scheduler.c](kernel/ros/ros_scheduler.c) | 14 | 13 | 81 |
| [kernel/memory](kernel/memory/) | 堆分配、用量与跟踪 | [runtime_heap.c](kernel/memory/runtime_heap.c) | 5 | 4 | 16 |
| [kernel/abi](kernel/abi/) | 内置程序注册、服务接口和回调表 | [native_registry.c](kernel/abi/native_registry.c) | 5 | 7 | 0 |

### 运行库

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [runtime/math](runtime/math/) | 软浮点、整数与数学函数 | [runtime_soft_arithmetic.c](runtime/math/runtime_soft_arithmetic.c) | 11 | 4 | 49 |
| [runtime/libc](runtime/libc/) | 字符串、内存、格式化和控制台 | [runtime_memory.c](runtime/libc/runtime_memory.c) | 8 | 5 | 28 |

### 硬件驱动

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [drivers/display](drivers/display/) | LCD 驱动、亮度和背光 | [lcd_controller.c](drivers/display/lcd_controller.c) | 6 | 3 | 17 |
| [drivers/rtc](drivers/rtc/) | 实时时钟与计数器 | [rtc_calendar.c](drivers/rtc/rtc_calendar.c) | 4 | 2 | 16 |
| [drivers/serial](drivers/serial/) | 串口、收发中断和控制台 | [system_uart.c](drivers/serial/system_uart.c) | 6 | 0 | 12 |
| [drivers/input](drivers/input/) | 按键扫描、触摸采样和输入中断 | [input_irq70.c](drivers/input/input_irq70.c) | 11 | 9 | 22 |
| [drivers/nand](drivers/nand/) | NAND、ECC、物理映射、块设备与 DMA | [fs_nand_read.c](drivers/nand/fs_nand_read.c) | 15 | 19 | 39 |
| [drivers/usb](drivers/usb/) | USB 控制器、端点、传输与 SCSI | [usb_controller_lifecycle.c](drivers/usb/usb_controller_lifecycle.c) | 19 | 23 | 134 |
| [drivers/power](drivers/power/) | 供电、唤醒与低功耗控制 | [launcher_iram_wake.c](drivers/power/launcher_iram_wake.c) | 4 | 4 | 16 |

### 文件系统

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [filesystem/fat](filesystem/fat/) | FAT 卷、目录项、长文件名和格式化 | [fs_volume_mount.c](filesystem/fat/fs_volume_mount.c) | 17 | 9 | 65 |
| [filesystem/files](filesystem/files/) | 路径、枚举、属性与文件流 | [fs_stream_openclose.c](filesystem/files/fs_stream_openclose.c) | 14 | 14 | 63 |

### 系统服务

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [services/power](services/power/) | 电源策略、媒体键、闹钟和提示 | [gui_power_dispatch.c](services/power/gui_power_dispatch.c) | 15 | 11 | 45 |
| [services/calibration](services/calibration/) | 触摸校准、标记和采样计算 | [input_calibration_events.c](services/calibration/input_calibration_events.c) | 7 | 7 | 13 |
| [services/handwriting](services/handwriting/) | 手写笔迹采集、识别和学习 | [pen_capture.c](services/handwriting/pen_capture.c) | 8 | 7 | 24 |
| [services/ime](services/ime/) | 输入法、软键盘和字符选择 | [gui_ime_main.c](services/ime/gui_ime_main.c) | 9 | 5 | 36 |

### 音频

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [audio/dsp](audio/dsp/) | IRAM 音频运算与语音处理 | [audio_iram_filters.c](audio/dsp/audio_iram_filters.c) | 13 | 3 | 82 |
| [audio/codecs](audio/codecs/) | 格式识别、解码器上下文与打开入口 | [audio_codec_bank.c](audio/codecs/audio_codec_bank.c) | 13 | 19 | 107 |
| [audio/engine](audio/engine/) | 播放、录音、混音、歌词和音频任务 | [audio_worker.c](audio/engine/audio_worker.c) | 21 | 31 | 86 |

### 桌面与启动器

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [shell/desktop](shell/desktop/) | 桌面窗口、鼠标及重绘调度 | [desktop_proc.c](shell/desktop/desktop_proc.c) | 11 | 5 | 77 |
| [shell/status](shell/status/) | 状态栏和时钟显示 | [status_window.c](shell/status/status_window.c) | 3 | 5 | 7 |
| [shell/launcher](shell/launcher/) | 启动器、开始菜单和程序加载 | [launcher_home.c](shell/launcher/launcher_home.c) | 13 | 19 | 51 |

### 内置应用

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [apps/explorer](apps/explorer/) | 资源管理器、复制粘贴与文件属性 | [resource_main.c](apps/explorer/resource_main.c) | 10 | 6 | 32 |
| [apps/file_dialog](apps/file_dialog/) | 公共文件选择框与文件列表 | [file_dialog_main.c](apps/file_dialog/file_dialog_main.c) | 7 | 5 | 29 |
| [apps/settings](apps/settings/) | 系统设置、配置持久化与滑块 | [system_settings_main.c](apps/settings/system_settings_main.c) | 11 | 13 | 89 |
| [apps/time](apps/time/) | 时间设置、日历与编辑界面 | [time_application.c](apps/time/time_application.c) | 6 | 3 | 40 |
| [apps/users](apps/users/) | 用户管理与配置 | [user_manager.c](apps/users/user_manager.c) | 8 | 3 | 27 |
| [apps/mp3](apps/mp3/) | 播放器窗口、播放列表与选项 | [mp3_window.c](apps/mp3/mp3_window.c) | 17 | 10 | 49 |
| [apps/usb](apps/usb/) | 原厂 USB 应用界面 | [stock_usb_application.c](apps/usb/stock_usb_application.c) | 2 | 2 | 7 |
| [apps/diagnostics](apps/diagnostics/) | 设备诊断与串口演示 | [diagnostic_run.c](apps/diagnostics/diagnostic_run.c) | 5 | 2 | 20 |
| [apps/format](apps/format/) | 格式化工具及界面资源 | [format_window.c](apps/format/format_window.c) | 1 | 2 | 2 |
| [apps/dictionary/search](apps/dictionary/search/) | 词典检索、查询控制器与通配符 | [dictionary_search_application.c](apps/dictionary/search/dictionary_search_application.c) | 10 | 6 | 44 |
| [apps/dictionary/view](apps/dictionary/view/) | 词典窗口、释义排版和阅读器 | [dictionary_viewer.c](apps/dictionary/view/dictionary_viewer.c) | 21 | 11 | 69 |
| [apps/dictionary/core](apps/dictionary/core/) | 词库接口、数据源、配置及下载 | [dictionary_application.c](apps/dictionary/core/dictionary_application.c) | 28 | 31 | 128 |

### 图形与控件

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [gui/controls/button](gui/controls/button/) | 按钮、单选与绘制 | [button_proc.c](gui/controls/button/button_proc.c) | 6 | 3 | 11 |
| [gui/controls/listbox](gui/controls/listbox/) | 列表框、滚动与选择 | [listbox_proc.c](gui/controls/listbox/listbox_proc.c) | 7 | 5 | 21 |
| [gui/controls/edit](gui/controls/edit/) | 编辑框、多行编辑与组合框 | [edit_proc.c](gui/controls/edit/edit_proc.c) | 15 | 13 | 45 |
| [gui/controls](gui/controls/) | 控件注册、滚动条、进度条、工具栏与树控件 | [basic_registration.c](gui/controls/basic_registration.c) | 15 | 16 | 79 |
| [gui/menu](gui/menu/) | 菜单栏、弹出菜单与菜单消息 | [gui_menu_create.c](gui/menu/gui_menu_create.c) | 10 | 10 | 56 |
| [gui/dialog](gui/dialog/) | 对话框、消息框与帮助窗口 | [gui_dialog.c](gui/dialog/gui_dialog.c) | 14 | 9 | 38 |
| [gui/events](gui/events/) | 消息队列、按键翻译和事件分发 | [gui_dispatch.c](gui/events/gui_dispatch.c) | 13 | 7 | 66 |
| [gui/text](gui/text/) | 字体、字符集、字形和文本绘制 | [gui_text_draw.c](gui/text/gui_text_draw.c) | 23 | 14 | 98 |
| [gui/images](gui/images/) | 位图、图标、GIF 与图像加载 | [gui_image_format.c](gui/images/gui_image_format.c) | 21 | 10 | 59 |
| [gui/graphics](gui/graphics/) | 绘图上下文、图元、区域与裁剪 | [gui_dc_lifecycle.c](gui/graphics/gui_dc_lifecycle.c) | 29 | 16 | 167 |
| [gui/gal](gui/gal/) | 显示传输、帧缓冲、位块和像素操作 | [gui_gal_drawing.c](gui/gal/gui_gal_drawing.c) | 23 | 12 | 100 |
| [gui/window](gui/window/) | 窗口、焦点、插入符、布局和重绘 | [gui_main_window.c](gui/window/gui_main_window.c) | 15 | 15 | 114 |
| [gui/core](gui/core/) | GUI 生命周期、类、对象与全局资源 | [gui_lifecycle.c](gui/core/gui_lifecycle.c) | 13 | 14 | 94 |

### 共享资源

| 模块 | 主要职责 | 首选文件 | C | 头文件 | 原厂入口 |
| --- | --- | --- | ---: | ---: | ---: |
| [resources](resources/) | 共享 ROM 资源地址与媒体数据布局 | [native_rom_tail.h](resources/native_rom_tail.h) | 0 | 5 | 0 |
