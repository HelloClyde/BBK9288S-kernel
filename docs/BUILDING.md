# 构建与发布

本工程直接补丁修改已固定SHA-256的9288S与600原厂KNL，使用固定原生ABI LLVM编译新增代码，不链接BDA应用SDK。`dependencies.lock.json`固定三个构建依赖附件；通过同一仓库的Release取得依赖，不需要跨仓库PAT。

Windows准备Python 3.11+、Git、GitHub CLI及MinGW GCC。`gh auth login`后执行：

```powershell
python tools/bootstrap.py
python -m pip install -r debugger/requirements-build.txt
python tools/prepare_theme_icons.py --check
python firmware-600/tools/build_sd_candidate.py
python firmware-600/tools/build_sd_candidate.py --target 9288s-reference
python firmware-600/tools/verify_bootstrap_alignment.py
python -m unittest discover -s firmware-600/tests -v
python firmware-600/tools/test_sd_candidate_qemu.py
python firmware-600/tools/test_usb_candidate_qemu.py
python firmware-600/tools/test_disk_reconnect_qemu.py
python firmware-600/tools/verify_model_backlight_qemu.py
python firmware-600/tools/test_unified_model_qemu.py
python firmware-600/tools/test_debug_candidate_qemu.py
python firmware-600/tools/test_debug_idle_qemu.py
python firmware-600/tools/test_debug_files_qemu.py
python firmware-600/tools/test_task_manager_qemu.py
python firmware-600/tools/test_runtime_settings_qemu.py
python firmware-600/tools/test_manager_candidate_qemu.py
python firmware-600/tools/test_shutdown_qemu.py
python firmware-600/tools/test_calibration_qemu.py
python tools/build_debug_client.py
python tools/package.py
python tools/verify_release.py (python tools/firmware_version.py --dist-dir)
```

若GCC不在PATH，可设置 `BBK_NATIVE_GCC` 为它的完整路径。`bootstrap.py --from-dir <目录>`支持离线校验依赖ZIP。原厂输入、工具链、QEMU和NAND路径可通过 `firmware-600/tools/config.py` 中的环境变量或构建参数覆盖。

产物包含唯一固件BIN、完整源码/客户端/许可/报告ZIP、Windows客户端EXE及SHA256SUMS。`9288s-reference`是未改动的原厂回归对照，不作为第二份发布固件。

打包会检查所有组件报告和已登记本地GUI证据的固件哈希。更改影响内核的源码后，必须重新运行对应验证并更新证据，不能把旧截图用于新哈希。完整NAND启动测试需要开发者自备原机NAND，使用专用副本；NAND不上传仓库。见 `smoke_sd_boot_qemu.py --help`。Actions仅执行所列主机/C33组件检查，复用源码中与确切内核哈希匹配的本地GUI证据，不声称在CI完成真机或整机NAND验收。

main/PR使用只读权限。`v<SemVer>`标签触发预发布任务，任务在同一runner完成构建、测试、打包、校验后上传Release；发布任务单独取得contents写权限。发布前核对固定依赖已存在、tag指向正确提交且版本未占用。

## 版本信息

GitHub Actions标签构建直接读取`GITHUB_REF=refs/tags/v...`（也支持`GITHUB_REF_TYPE=tag`和`GITHUB_REF_NAME`），该tag优先于仓库`VERSION`。分支和本地构建回退到`VERSION`；无需联网查询最新Release或依赖本地Git标签。只接受最长63个ASCII字符的`v<SemVer>`，非法tag在编译前报错。

系统设置中的原厂“版本信息”入口保留，型号与完整tag显示在可滚动正文顶部，机型使用启动时已缓存的同一引导器指纹判断：已知600为`BBK V600`，其余走`BBK 9288S`兼容路径。识别边界见`MODEL_SELECTION.md`。标题保持短文本，避免向原厂32字节标题缓冲区写入长版本号。

打包器拒绝固件内tag与本次解析结果不同的旧二进制；完整包内源码`VERSION`会固定为实际发布版本，保证不带Git和CI环境也能重建同一固件。组件回归在`test_unified_model_qemu.py`检查两种机型实际启动文本，`smoke_sd_boot_qemu.py --system-info-ui`验证原厂GUI正文、滚动和关闭（需独立NAND副本）。

任务管理的完整GUI验证使用独立冷启动：`smoke_sd_boot_qemu.py --nand <原机NAND> --output-dir <独立输出目录> --task-manager-ui --skip-launcher-probe`，600分支再加`--loader-fixture`，9288S兼容分支加`--leave-card-pin`。不要与其他UI/USB夹具合并；后者会改变原生连接状态或留下合成输入。原有远程触摸停止后再用QMP物理笔的重入边界未宣称修复。

新增设置与开机资源的完整GUI验证使用独立NAND副本及原生FAT扇区夹具：

```powershell
python firmware-600/tools/smoke_sd_boot_qemu.py --nand <原始NAND备份> --output-dir firmware-600/build/settings-native --leave-card-pin --runtime-settings-ui
python firmware-600/tools/smoke_sd_boot_qemu.py --nand <原始NAND备份> --output-dir firmware-600/build/settings-600 --loader-fixture --runtime-settings-ui
```

此参数与其他GUI/USB夹具互斥，避免共享状态影响验收。音频Open/Play/Stop/Close在边界截获以核对参数及所有权，不作为声学验证。

原生设置集成及固定编译器的界面翻译单元优化限制，见 [RUNTIME_SETTINGS.md](../firmware-600/research/RUNTIME_SETTINGS.md)。

alpha.25皮肤的原生GUI验证使用另一个独立冷启动，不与上述GUI夹具合并：

```powershell
python firmware-600/tools/smoke_sd_boot_qemu.py --nand <原始NAND备份> --output-dir firmware-600/build/theme-native --leave-card-pin --theme-ui --skip-launcher-probe
python firmware-600/tools/smoke_sd_boot_qemu.py --nand <原始NAND备份> --output-dir firmware-600/build/theme-600 --loader-fixture --theme-ui --skip-launcher-probe
```

报告检查原生输入回调保留、开始菜单音量拖动、USB菜单取消、按钮普通／按下／禁用／确定／取消、实际字形居中、状态栏主题及字体／绘图句柄恢复。图标源码通过 `prepare_theme_icons.py --check` 校验；可用 `--preview <PNG路径>` 生成放大图册。

`--skip-launcher-probe`可用于省略字典/A盘预探针的对照测试，报告记录这一选项。本版任务管理正式证据中9288S使用该选项，600使用默认探针；带/不带探针均观察到早期进入异常，原因未定，见[验证说明](VALIDATION.md)。通过结果不代表启动稳定性已修复。

alpha.23的两个任务管理GUI证据均使用`--skip-launcher-probe`，其范围只覆盖从校准后原生桌面进入的场景；默认探针后观察到的早期进入异常单独记录，不将通过的GUI检查视为冷启动稳定性证明。
