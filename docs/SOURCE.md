# 源码来源

仓库 https://github.com/HelloClyde/BBK9288S-kernel

系统 C 源码分支 https://github.com/HelloClyde/BBK9288S-kernel/tree/original-firmware-c

本次查询远端分支提交为 8b01f2085ce0114da0a03ad0a41d2155c5fecef4。本地独立项目以已经模拟器验证的 9288S-C-dev/versions/r8/firmware-rebuild 为输入整理。其 1,087 个 C 和头文件中，下列 6 个与该远端提交不同。源码未在本次整理中推送。

- src/apps/users/user_recovery_window.c
- src/apps/users/user_storage.c
- src/drivers/rtc/rtc_calendar.c
- src/gui/gal/gui_packed_operations.c
- src/gui/text/gui_text_words.c
- src/shell/status/native_clock_display.h

本地项目根目录直接放 src、profiles 和 abi。构建器及所需工具从同一 R8 树中提取，只修订源码索引的资源路径。src/README.md 调整了相对路径。恢复的系统 C 文件内容保持本次整理前的本地 R8 版本。

resources/ 为当前用户已有原始资源生成的声明数据，与代码分别保留。不能从公共 GitHub 分支直接取得这部分本地数据。vendor/ 保存当前本机实际使用的工具链与 Python 依赖。完整的本地目录可复制到另一 Windows 路径使用。
