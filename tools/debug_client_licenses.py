# SPDX-License-Identifier: GPL-3.0-only
"""Collect the Windows client runtime licenses (derived from BBK9288-debug)."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def official_license(url: str, destination: Path) -> dict:
    with urlopen(url, timeout=60) as response:
        data = response.read(256 * 1024)
    if not data or len(data) >= 256 * 1024 or b"copyright" not in data.lower():
        raise ValueError("Unexpected official license content: " + url)
    destination.write_bytes(data)
    return {"source_url": url, "sha256": digest(destination)}


def collect_licenses(destination: Path) -> dict:
    from PyInstaller.utils.hooks.tcl_tk import tcltk_info
    import tkinter as tk

    destination.mkdir(parents=True, exist_ok=False)
    python_license = next((Path(sys.base_prefix) / name for name in
                           ("LICENSE.txt", "LICENSE_PYTHON.txt", "LICENSE")
                           if (Path(sys.base_prefix) / name).is_file()), None)
    if python_license is None:
        raise ValueError("Installed CPython license is missing")
    shutil.copyfile(python_license, destination / "CPython-LICENSE.txt")
    components = {"CPython": {"version": sys.version.split()[0]}}
    for package in ("Pillow", "pyserial", "PyInstaller"):
        distribution = importlib.metadata.distribution(package)
        notices = [path for path in distribution.files or []
                   if path.name.upper().startswith(("LICENSE", "COPYING", "NOTICE"))]
        target = destination / package
        target.mkdir()
        components[package] = {"version": distribution.version}
        for index, path in enumerate(notices):
            shutil.copyfile(distribution.locate_file(path), target / f"{index}-{path.name}")
        if not notices:
            if package != "pyserial" or distribution.version != "3.5":
                raise ValueError("Installed package license is missing: " + package)
            source = ROOT / "debugger/third-party/pyserial-3.5-LICENSE.txt"
            if digest(source) != "f91cb9813de6a5b142b8f7f2dede630b5134160aedaeaf55f4d6a7e2593ca3f3":
                raise ValueError("Pinned pyserial notice SHA-256 mismatch")
            shutil.copyfile(source, target / "LICENSE.txt")
            components[package].update({"source_url": "https://github.com/pyserial/pyserial/blob/v3.5/LICENSE.txt",
                                       "sha256": digest(source)})
    root = tk.Tk()
    root.withdraw()
    versions = {"tcl": str(root.tk.call("info", "patchlevel")),
                "tk": str(root.tk.call("package", "require", "Tk"))}
    root.destroy()
    for component, folder in (("tcl", tcltk_info.tcl_data_dir), ("tk", tcltk_info.tk_data_dir)):
        version = versions[component]
        target = destination / (component + "-license.terms")
        local = Path(folder) / "license.terms"
        components[component] = {"version": version}
        if local.is_file():
            shutil.copyfile(local, target)
        elif component == "tcl" and version == "8.6.12":
            source = ROOT / "debugger/third-party/tcl-8.6.12-license.terms"
            if digest(source) != "c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16":
                raise ValueError("Pinned Tcl notice SHA-256 mismatch")
            shutil.copyfile(source, target)
            components[component].update({"source_url": "https://github.com/tcltk/tcl/blob/core-8-6-12/license.terms",
                                          "sha256": digest(source)})
        else:
            tag = "core-" + version.replace(".", "-")
            components[component].update(official_license(
                f"https://raw.githubusercontent.com/tcltk/{component}/{tag}/license.terms", target))
    components["files"] = [{"path": p.relative_to(destination).as_posix(), "sha256": digest(p)}
                           for p in sorted(destination.rglob("*")) if p.is_file()]
    (destination / "BUILD-COMPONENTS.json").write_text(json.dumps(components, indent=2) + "\n", encoding="utf-8")
    return components
