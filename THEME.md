# XP 风格灰阶界面（alpha.26）

按 XP 默认 Luna 的细圆角、浅色按钮面、内高光和状态边框做灰阶适配。学习机仍使用原生四级灰度，不改变 LCD 模式、分辨率或字库；不包含 Windows 的字体、图标或位图资源。

- 普通文本按钮使用真正的 12 点阵私有绘图上下文，文字按该上下文居中。默认／焦点、按下、禁用与普通状态分别绘制，复选框保留选中和三态显示。位图、自绘、多行及特殊对齐按钮仍交给原生绘制。
- 活动窗口标题沿用原来的高度和关闭命中区域，使用灰阶横向渐变与小字号标题；扩展设置页会清除原生非活动标题遗留的两行溢出。
- 开始菜单保持单列和原来的点击区域：目录、帮助、MP3、音量、USB、待机、关机。顶部为 BBK 横幅，图标为自行绘制的 16×16 灰阶像素图；音量滑块仍由原生系统处理。
- 状态栏保留原来的开始、输入、声音、软键盘、时间及背光入口。输入、扬声器／静音、键盘和灯泡改为黑白高对比点阵，16×16原尺寸逐像素绘制；去掉细碎灰色阴影。背光读取实际档位，9288S显示开／关，V600显示关闭／亮度1／亮度2，灯泡用斜线和不同光线区分。
- 时间改为统一浅灰底黑字，取消白色嵌框。六处原厂时钟文字调用只调整颜色，保留原厂字体、RTC、24小时／12小时格式和AM／PM交替规则。使用原生浅灰索引2，避免固定ROM的RGB查表把两档灰色合为一档。
- 原厂局部重绘关闭即时绘图后，状态栏覆盖层通过MemToScreen将160×20范围一次提交到LCD显存，防止背光切换后留下原厂图标。点击、拖动和系统命令继续转发原厂回调，不逐像素刷屏。

图标数据由 [prepare_theme_icons.py](tools/prepare_theme_icons.py) 生成，直接编入内核，不需要额外系统目录或 SD 卡文件。运行 `python tools/prepare_theme_icons.py --check` 检查生成数据是否一致。

主题仅在 GUI 初始化成功后启用，共用一个常驻 12 点阵字体；按钮绘图上下文随原生控件销毁。开始菜单和状态栏的主题回调在任务管理器中仍作为受保护的系统窗口。新代码分别放在既有保留区的空隙中，构建时检查与 SD、引导代码及资源管理代码不重叠；保留区仍为 192 KiB。

参考：[Microsoft Windows XP Visual Guidelines，第 29 页起的控件规范](https://ofifacil.com/ideas-ejemplos/manuales-identidad-imagen-corporativa-corporative-manuals/243-217-Microsoft-Windows-XP-corporate-identity-manual-identidad-corporativa-brand-guidelines.pdf#page=29)。这是灰阶适配，实机 LCD 的对比度与触笔效果仍需真机确认。完整验证边界见 [VALIDATION.md](docs/VALIDATION.md)。
