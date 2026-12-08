# 构建与发布

本工程直接补丁修改已固定SHA-256的9288S与600原厂KNL，使用固定原生ABI LLVM编译新增代码，不链接BDA应用SDK。`dependencies.lock.json`固定三个构建依赖附件；通过同一仓库的Release取得依赖，不需要跨仓库PAT。

Windows准备Python 3.11+、Git、GitHub CLI及MinGW GCC。`gh auth login`后执行：

```powershell
python tools/bootstrap.py
python -m pip install -r debugger/requirements-build.txt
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
python firmware-600/tools/test_manager_candidate_qemu.py
python firmware-600/tools/test_shutdown_qemu.py
python firmware-600/tools/test_calibration_qemu.py
python tools/build_debug_client.py
python tools/package.py
python tools/verify_release.py dist/v0.2.0-alpha.15
```

若GCC不在PATH，可设置 `BBK_NATIVE_GCC` 为它的完整路径。`bootstrap.py --from-dir <目录>`支持离线校验依赖ZIP。原厂输入、工具链、QEMU和NAND路径可通过 `firmware-600/tools/config.py` 中的环境变量或构建参数覆盖。

产物包含唯一固件BIN、完整源码/客户端/许可/报告ZIP、Windows客户端EXE及SHA256SUMS。`9288s-reference`是未改动的原厂回归对照，不作为第二份发布固件。

打包会检查所有组件报告和已登记本地GUI证据的固件哈希。更改影响内核的源码后，必须重新运行对应验证并更新证据，不能把旧截图用于新哈希。完整NAND启动测试需要开发者自备原机NAND，使用专用副本；NAND不上传仓库。见 `smoke_sd_boot_qemu.py --help`。Actions仅执行所列主机/C33组件检查，复用源码中与确切内核哈希匹配的本地GUI证据，不声称在CI完成真机或整机NAND验收。

main/PR使用只读权限。`v`加VERSION的标签触发预发布任务，任务在同一runner完成构建、测试、打包、校验后上传Release；发布任务单独取得contents写权限。发布前核对固定依赖已存在、tag指向正确提交且版本未占用。
