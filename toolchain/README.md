# 外部 S1C33 工具链

本目录仅保留已有 native ABI 补丁及 LLVM 许可证，不分发工具链二进制。

上游为 `https://github.com/autch/llvm-s1c33.git`；历史源码记录的基点为 `f6e7f2d31f56b80e74f116f96f6fac5ffb126cf7`。`9288-gnu33-abi.patch` 记录参数 R6–R9、返回 R4／R5、保留 R15 的已有修改。补丁是源码来源资料，不是已经从该提交完整复现当前编译器的证明。

当前受测编译器实际为 Clang 22.1.1，确切二进制 SHA-256 位于根目录 `dependencies.lock.json`。不要用历史压缩包名或安装目录名推断版本，也不要把单独重建的实验编译器直接替换到固定构建中。
