# 不读取整份原厂 KNL 的离线对照构建

此工具用于复现一份已验收的精简固件，结果仅供本地检查和模拟器使用。两个布局都依赖原厂数据以及各自的 3,186 字节外部模块。输出仍有外部可执行代码。修改代码后的新版本需要重新建立基准，工具会拒绝与指定基准不一致的目标文件。

## 从 C 声明重编只读资源

导出时可以在下方 resources 命令后加上 `--factory-data $factory`。$factory 是本地固定的原厂 KNL，导出器只读校验，只提取已分类的数据。请将生成的资源放在源码仓库之外。两套布局共用 8 份只读数据 C 声明、5 条启动标签和 2 段私有表字段。每套布局仍有一份外部账户恢复对象。后续 build 命令不变，可以在没有原厂 KNL 的新目录编译。

这种模式重新编译 608 份 C 单元，其中 8 份仅定义只读数据。编译后逐个核验对象摘要、节属性、文件系统指针和链接结果。输出 offline.json 的 resource_format 为 typed-c-v1，reused_table_objects 为 0。未指定 --factory-data 时仍使用下面的旧格式。各格式均未完成外部模块还原和实机验证。

## 生成 FAT 文件名转换表

只需在导出时加上 `--generate-nls` 和 `--factory-data $factory`。这里的 `$factory` 指向已校验的原厂 KNL，`$resources` 应指向一个全新的本地目录。

```powershell
python -B firmware-rebuild/tools/resource_build.py resources --direct $direct --trial $trial --summary-sha256 $summary --out $resources --factory-data $factory --generate-nls
```

此选项会从资源包中省去 309,203 字节的 C 声明文本。离线重编时，`tools/rom_fs_usb.py` 按 GBK、私用区和兼容字符规则重新生成两张表及配套字段。编译后的数据仍占 102,896 字节，内核大小不变。USB 描述符、卷模板及其他私有资源仍在本地导出时校验和保留。

将这次导出的清单摘要用于下方 `build` 命令。成功后，`offline.json` 应记录 `resource_format` 为 `typed-c-nls-v1`、`compiled_C` 为 608、`reused_table_objects` 为 0。仅指定 `--factory-data` 时保留 `typed-c-v1` 的完整声明。更换格式时请重新导出并核验清单。

## 输入

需要 Python 3.11、pyelftools、项目指定的 C33 Clang、LLD 和 llvm-objcopy。先按 DIRECT-C.md 完成同一份源码两套布局的验收。保留各布局独立构建目录、包含两条证明的 summary.json 和外部对象。基准摘要取自已核对的验收记录。不得把候选目录中临时生成的摘要当成已核验的摘要。

本地准备一次资源目录。命令在源码根目录运行，参数 $direct、$trial、$summary、$resources、$manifest、$bin 和 $out 分别指向验收目录、外部对象目录、验收摘要、新资源目录、资源摘要、工具链 bin 目录和全新输出目录。

```powershell
python -B firmware-rebuild/tools/resource_build.py resources --direct $direct --trial $trial --summary-sha256 $summary --out $resources
```

这一步核对既有构建的证据、输入和结果，读取精简镜像以核验摘要并提取 64 字节头格式。新目录中只有两份链接脚本、两份外部对象、四份 C 声明或表定义及一份原型头、八份数据对象、一份启动数据输入、头模板和资源清单。妥善保存输出的清单摘要。资源目录仅供本地使用，不要放进源码仓库。

## 重编

之后可单独使用源码、资源目录和工具链。无需接入学习机、NAND、模拟器或原厂 KNL 文件。

```powershell
python -B firmware-rebuild/tools/resource_build.py build --resources $resources --manifest-sha256 $manifest --bin $bin --out $out --jobs 4
```

使用旧版对象格式时，两套布局共用 600 份重新编译的目标文件。其中包含启动记录的 C 定义，编译时从固定的只读数据对象提取 5 个标签和 2 段私有数据，其余字段由 C 定义产生。8 份地址固定的只读资源对象单独列出。文件系统的两条 NLS 表重定位在链接前后复核。工具逐个核对 C 目标文件，复核 ELF 和 KNL 内容、RAM 分配及外部代码边界，在输出目录生成 offline.json。

离线重编验证内容相同，不能证明所有原厂路径、硬件时序、栈深度或外部模块已完成还原。若摘要或目标文件不符，保留分歧报告，重新从输入、源码和工具链排查。
