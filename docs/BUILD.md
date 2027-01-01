# 本地独立构建验证

本目录的三次全量编译均成功，且固件与已验证 R8 摘要一致。第二次编译使用精简后的 tools，Python 隔离模式并禁用用户站点包。原厂 BIN、外部 SDK 和 QEMU 环境变量指向不存在的路径。

```powershell
python -I -B -X utf8 build.py --verify-baseline
```

三次均生成 608 个新的 C 目标文件，未复用任何预编译目标。有效输入为 src、profiles、abi、tools、resources、vendor 及根目录构建入口。系统代码中有必要的内联汇编，不需要额外的历史可执行模块。

| 布局 | 文件大小，含 64 字节 KNL 头 | SHA-256 |
| --- | ---: | --- |
| system-linked | 4164348 | bc509d180e8af93506b31edc1959488ffb36b74ceec12abeb77b9577a363ba70 |
| system-moved | 4168444 | b5bb023b2569c1213391b40162f0bf25d04247d6cd05c555b1b646793123ae25 |

默认主布局的文件是 build/system-linked/kernel.bin。第二份位于 build/system-moved/kernel.bin。每份 kernel.bin 与本次构建的 guest-only.knl 字节完全相同，保留原厂 KNL 容器头与校验字段。bin 扩展名不表示去掉固件头。

输出目录的 BUILD-RESULT.json 记录此次构建结果，development.json 记录源文件、编译目标和布局。kernel.bin 已核对长度和 KNL 校验和。供电、背光、真实 USB 插拔与 SD 兼容仍需真机测试。

第三次将精简后工程整体复制到含空格的独立目录，直接运行 build.ps1。两份固件的摘要与前两次完全相同。机器可读记录见 BUILD-VERIFIED.json。临时验证副本保存在本工程之外。
