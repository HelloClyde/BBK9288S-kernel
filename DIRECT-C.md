# 独立链接与版本配对

在干净目录准备同批源码、工具链、模拟器及固定原厂数据，具体路径沿用主说明。仅供离线验证，禁止用于刷机。仍有一个 3,186 字节外部模块，内部包含指向 C 代码的地址。代码布局变化后，以前生成的外部目标文件可能指向错误位置。

先在兼容构建目录完成两种布局的构建与检查。运行 `python -B firmware-rebuild/tools/link_reduced.py --out <新目录>`。每个布局目录会生成外部目标文件 `external.o` 和验收对照文件 `report.json`。将这两项与该批验证记录中对应的报告 SHA-256 配套保存。不要将它们加入源码。

在另一个干净的源码目录中，使用同一布局的文件运行独立链接。以下命令以主布局为例，切换时一并更换布局、文件和摘要。

```powershell
python -B firmware-rebuild/tools/direct_c_link.py --layout system-linked --external <目录>/system-linked/external.o --reference <目录>/system-linked/report.json --reference-sha256 <验收记录中的摘要> --out <另一个新目录>
```

链接器核对布局、源码配置、外部对象及其有效载荷、回调与初始化表、RAM 加载范围和完整输出摘要。两个布局应分别与相同布局的精简镜像逐字节一致。压缩包不附带原厂模块，独立链接成功仍需逐项验证动态执行路径与真机行为。
