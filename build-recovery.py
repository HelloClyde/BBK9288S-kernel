# SPDX-License-Identifier: Apache-2.0
"""Reproduce the two reference layouts and the reduced emulator images on Windows."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
FW = ROOT / "firmware-rebuild"
BUILD = FW / "build"
LOGS = BUILD / "recovery-logs"
ENV = dict(os.environ, PYTHONIOENCODING="utf8", PYTHONDONTWRITEBYTECODE="1")


def digest(file):
    with file.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


def inputs():
    lock = json.loads((ROOT / "dependencies.lock.json").read_bytes())
    for key in ("original_kernel", "toolchain", "qemu", "sdk_headers"):
        name = lock[key]["environment"]
        if not ENV.get(name):
            raise SystemExit(f"Set {name} first. See docs/BUILDING.md.")
        ENV[name] = str(Path(ENV[name]).resolve(strict=True))
    for key, suffix, field in [
        ("original_kernel", "", "sha256"),
        ("toolchain", "bin/clang.exe", "clang_exe_sha256"),
        ("qemu", "", "executable_sha256"),
    ]:
        item = lock[key]
        file = Path(ENV[item["environment"]]) / suffix
        if not file.is_file() or digest(file) != item[field]:
            raise SystemExit(f"Input mismatch for {key}. See dependencies.lock.json.")
    for key in ("CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH", "OBJC_INCLUDE_PATH", "CLANG_RESOURCE_DIR"):
        ENV.pop(key, None)


def run(label, tool, *args):
    command = [sys.executable, "-B", str(FW / "tools" / (tool + ".py")), *args]
    log = LOGS / (label + ".log")
    with log.open("xb") as output:
        result = subprocess.run(command, cwd=ROOT, env=ENV, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"{label} failed. See {log}")
    print(f"Passed {label}", flush=True)


def layout(name):
    dest = BUILD / name
    (dest / "native").mkdir(parents=True)
    for cache in (BUILD / "baseline").glob("opcode-*"):
        shutil.copy2(cache, dest / "native" / cache.name)
    args = ("--out", str(dest), "--c-address", "0x2397000") if name == "system-moved" else ()
    run(name, "build_system_c", *args)


def main():
    if sys.version_info < (3, 11) or not __debug__:
        raise SystemExit("Use Python 3.11+ with assertions enabled.")
    inputs()
    if BUILD.exists():
        raise SystemExit(f"Use a clean checkout. Existing build preserved at {BUILD}")
    LOGS.mkdir(parents=True)
    run("baseline", "rebuild_native", "--refresh-opcodes")
    run("subsystems", "rebuild_subsystems")
    with ThreadPoolExecutor(max_workers=4) as pool:
        moved = pool.submit(layout, "system-moved")
        layout("system-linked")
        tests = [pool.submit(run, tool, tool) for tool in (
            "verify_typed_callbacks_runtime", "audit_c_stack", "preflight_oracle_metadata",
            "audit_ros_core", "verify_dictionary_methods", "verify_dictionary_count_methods",
            "verify_audio_control_sdk")]
        for test in tests:
            test.result()
        moved.result()
    run("reduced", "link_reduced", "--out", str(BUILD / "guest-reduced"))
    report = json.loads((ROOT / "docs/recovery-r8.json").read_bytes())
    for name, item in report["layouts"].items():
        for file, key in [(BUILD / name / "kernel-system-C.bin", "reference_sha256"),
                          (BUILD / "guest-reduced" / name / "guest-only.knl", "reduced_sha256")]:
            value = digest(file)
            raw = file.read_bytes()
            if (len(raw) != item['bytes'] or
                    sha256(raw[64+0x99080:64+0x99100]).hexdigest() != report['clock_data_sha256']):
                raise SystemExit(f"Clock and pixel data mismatch in {file}")
            if item[key] != value:
                raise SystemExit(f"Baseline mismatch {file} {value}")
            print(value, file.relative_to(ROOT))
    print("Both layouts match the R8 public recovery build. Emulator only. Do not flash.")


if __name__ == "__main__":
    main()
