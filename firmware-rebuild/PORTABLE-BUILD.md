# 可变长度的离线 C 开发构建

在上一次通过的完整构建上准备一份私有资源。后续可以修改普通 C 函数、头文件和函数长度，删除已迁移的符号别名，在空目录编译 608 个 C 单元，生成两套布局。此命令不读取原厂内核或旧程序。重编后需要另做模拟器回归。

## 模块查找

从仓库根目录运行 `python -B firmware-rebuild/tools/modules.py --check`，检查源码和头文件。还可追加 `--manifest <portable.json 的路径>` 核对开发资源清单。精简资源包会从源码配置重建目标顺序。

[源码导航](src/README.md)列出模块和入口。编译器直接读取模块中的 C 文件，通过临时 Clang 映射查找头文件。文件名在所有模块中唯一，清单仍按原文件名定位。构建报告的 `source_inventory.origins` 记录真实模块路径。

## 输入文件

首次准备需要同一份已验证源码的以下文件。

- 由 resource_build.py resources 加 --factory-data 生成的资源目录及已核实的 bundle.json SHA-256。
- 离线重编后 system-linked 目录中的 output.elf。
- 完整构建后 system-linked 目录中的 system-C-build-validation.json。
- 对应的 profiles/system-c-recovery-9288s.json。

在 firmware-rebuild 目录运行。$private 和 $out 应指向尚未创建的目录。$bin 是项目 C33 工具链的 bin 目录。

```powershell
python -B tools/portable_build.py prepare --resources $resources --manifest-sha256 $manifest --profile $oldProfile --elf $elf --validation $validation --out $private
```

保留最后一行输出的清单摘要作为 $digest。私有资源含原厂数据、链接脚本和一个 3,186 字节的外部模块，不应放入源码仓库。两个布局共用同一外部对象。程序按既有构建记录添加标准 ELF 重定位信息，核对原有的 134 个调用及 1 个双扩展字地址。外部对象中的原始正文保持不变。

## 从源码生成链接布局

准备与当前源码配置一致的资源包时，可以在上面的 prepare 命令末尾加上 --source-layout。导出器从 profiles 下的入口、布局和接口清单生成两份链接脚本，核对已验收的脚本摘要和 608 个目标的顺序。资源包不再携带旧配置副本、两份链接脚本和完整编译清单。只读数据、文件头模板和外部账户模块仍需单独提供。

日常修改 C 函数和头文件时继续用同一条 build 命令。development.json 中 layout_format 为 profile-link-v1 表示采用源码布局。更换固定 RAM、硬件地址或接口清单后，要用通过对照的新配置重新准备资源。以前导出的资源包仍走原有校验路径。

## 修改后编译

在新源码的 firmware-rebuild 目录运行。此时只需要新源码、工具链、私有资源和清单摘要。

```powershell
python -B tools/portable_build.py build --resources $private --manifest-sha256 $digest --bin $bin --out $out --jobs 4
```

查看 development.json 的源树摘要、资源摘要、对象清单、外部代码用量、两个镜像摘要和内存预算。程序会检查外部模块所有未重定位字节、每条链接引用、固定 RAM、入口集合及镜像边界。两个 guest-only.knl 仅用于模拟器。ELF 会保留新增的重定位元数据，其摘要与旧版按布局单独生成外部对象的构建不同。

仅支持原有输入文件集合、固定 RAM 和接口。更改资源、指令区分组、硬件入口或 API 表须重新审核。保留 resource_build.py build 的严格复现流程，用于对照每个目标文件、ELF 和 KNL。此开发构建不能证明外部服务已还原成 C，不能替代动态回调、栈、中断时序或真机验收。

## 外部对象与词典表

开发构建在输出目录生成 provider.o。工具链仅给原外部对象的两个既有入口添加函数符号，随后检查对象正文和 404 条重定位记录完全一致。两个 C 调用点必须解析到该对象所在的节。链接脚本仅断言位置，不能代替对象提供实现。严格复现仍可检查旧版绝对符号。账户服务仍依赖同一个外部模块。

旧资源包允许同时删除四个词典方法表的探测链接地址。正式链接必须由四个只读 C 对象提供 40 个指针。若表地址改变、缺失其一、重新引入已删除的绑定，构建会停止。资源包中的固定 RAM 和其他入口约束仍生效。


## 辅助函数和只读常量

开发链接将辅助函数放在 .c_support，常量放在 .ro_adp_mode 和 .ro_support。ADP 文件模式按 4 字节对齐，后续常量池仍允许 8 字节对齐。链接器保留原有填充字节。构建会检查 ELF 段权限、常量与函数符号归属、映射文件中每项的来源、对齐及填充。development.json 每个布局的 support 给出实际代码、常量和段内填充的字节数。budget.payload_bytes.support_constants 包含只读段内的填充。

严格复现旧链接脚本时继续按 mixed_support 统计。KNL 本身不携带 ELF 段权限，这项检查不表示真机已启用内存保护。


## 旧 BDA 接口的开发链接

开发构建从 subsystems-9288s.json 的 557 个固定槽位和系统配置里的原地址生成 native_api_tables.c。GUI 表有 465 个有效地址、5 个保留空槽，ROS 有 57 个，文件系统有 30 个。时间设置仍经过无参 SDK 适配函数。表中存的是入口地址，调用方必须使用相应的 SDK 函数原型。

abi/native_bda_providers.h 声明的是实际 C 实现。编译前用此头文件检查所有入口源文件及运行库表。原来 383 个 GUI 链接器别名由直接符号引用替代。两种布局都会核对表位置、保留空槽、重定位、C 函数定义和镜像字节。开发链接的表对象与严格复现的旧表对象不同，表内实际数值应一致。私有输入中的旧声明只用于历史复现，不应覆盖当前 C 头文件。

改变 SDK 接口时要分别核对公开原型、调用约定和实现声明。新增的专用表检查如下。实际运行外部应用仍需单独测试。

- 音频目录和表共 31 处重定位，30 个接口由 10 个实现文件提供。头文件 native_bda_audio.h 供目录和回调表共用，构建根据 SDK 类型检查实现。
- 词典目录指向 28 个接口。主表和镜像表各检查 28 处重定位。SDK 仅给出目录地址，函数原型取自还原的实现。选择框入口还要保存 R1。只有主表地址的业务用途得到确认，镜像表的调用方仍待确认。
- development.json 中 audio_contract 和 dictionary_contract 记录编译检查。每种布局的 audio 和 dictionary 分别记录实际链接后的检查结果。
