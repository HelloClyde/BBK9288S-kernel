# 来源与许可范围

本地 C 固件项目从 R8 验证目录整理。保留原有源码署名和声明。

根目录 LICENSE 适用于有权许可的自有构建和整理工具。恢复的原厂实现、原始资源、字体和数据的权利归相应权利人，不因放入本目录而获得统一开源授权。

- resources/ 包含当前用户本地已有原厂数据的 C 声明、链接布局与 64 字节 KNL 头。没有预编译 .o，也没有完整原厂 BIN。该目录随本地工程保留，公开仓库不分发这些资源。
- vendor/toolchain/ 为本地固定版本 LLVM S1C33 工具链。许可见其 LLVM-LICENSE.TXT，版本与 ABI 补丁见 manifest.json 和 9288-gnu33-abi.patch。
- vendor/python/elftools/ 为 pyelftools。许可及版本见 vendor/python/pyelftools-info/。
- 本地工具链和资源便于离线构建，上传远端时须分别核对再分发范围。
