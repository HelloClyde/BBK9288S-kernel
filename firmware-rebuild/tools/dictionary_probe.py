# SPDX-License-Identifier: Apache-2.0
"""Compile and seal all 40 dictionary method pointers in the C probe.

The normal code segment is still emitted as C-probe.bin. A runner that
exercises dictionary methods in isolation must also load C-dictionary.bin
at the reported fixed address. Full builds independently compile these
tables and compare every linked method pointer against this fragment.
"""

from pathlib import Path
import hashlib
import struct
import subprocess

import fixed_c_data_symbols as owners
from fixed_c_data_symbols import require

METHODS = {
    "native_dictionary_configure_methods": ("ROM_dictionary_configure_method_slots", "Configure"),
    "native_dictionary_open_methods": ("ROM_dictionary_method_slots", "Open"),
    "native_dictionary_classify_methods": ("ROM_dictionary_classify_method_slots", "Classify"),
    "native_dictionary_count_methods": ("ROM_dictionary_count_method_slots", "Count"),
}
TABLES = owners.selected(METHODS)
FILENAME = "C-dictionary.bin"


def enabled(spec):
    keys = [name for name, _ in METHODS.values()]
    active = [k for k in keys if spec.get(k)]
    if not active:
        return False
    require(active == keys, "incomplete dictionary table family")
    by_name = {row["name"]: row for row in spec["functions"]}
    for index, table in enumerate(TABLES):
        require(
            table.name not in spec["bindings"] and table.name not in spec.get("imports", {}),
            "numeric dictionary binding",
        )
        require(
            table.size == 40 and table.address == TABLES[0].address + index * 40,
            "dictionary data extent",
        )
        key, method = METHODS[table.name]
        slots = spec[key]
        require(len(slots) == 10, "dictionary method count")
        for i, slot in enumerate(slots):
            name = f"native_dictionary_{method}Builtin{i}"
            require(
                slot["provider"] == name
                and slot["index"] == i
                and int(slot["address"], 16) == table.address + 4 * i
                and name in by_name
                and int(slot["original_target"], 16) == int(by_name[name]["start"], 16),
                "wrong slot " + name,
            )
    return True


def layout():
    return "".join(
        f" {k.section} {k.address:#x} : {{ KEEP(*({k.section})) }}\n"
        f" ASSERT(SIZEOF({k.section}) == {k.size} && {k.name} == {k.address:#x}, "
        f'"invalid dictionary C object {k.name}")\n'
        for k in TABLES
    )


def compile_objects(src, out, clang):
    # Keep probe-only objects out of the main C/*.o input list.
    directory = out / "dictionary"
    directory.mkdir(exist_ok=True)
    objects = []
    for k in TABLES:
        obj = directory / k.object_file
        source = src / Path(k.object_file).with_suffix(".c")
        subprocess.run(
            [
                clang,
                "--target=s1c33-none-elf",
                "-O0",
                "-ffreestanding",
                "-fno-builtin",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Werror=incompatible-function-pointer-types",
                "-I",
                src,
                "-c",
                source,
                "-o",
                obj,
            ],
            check=True,
        )
        owners.verify_elf(obj, mode="object", active_names=[k.name])
        objects.append(obj)
    return objects


def extract(data, spec):
    """Reject stale addresses, dropped RELA records, array overlap and provider swaps."""
    require(enabled(spec), "no dictionary tables")
    owners.verify_elf_bytes(data, mode="whole", active_names=METHODS)
    image = owners.ELF32(data)
    targets = {v["name"]: v for v in image.symbols if v["bind"] == 1 and v["type"] == 2}
    result = bytearray()
    for k in TABLES:
        (section,) = [s for s in image.sections if s["name"] == k.section]
        payload = image.payload(section)
        records = [s for s in image.sections if s["type"] == 4 and s["info"] == section["index"]]
        require(
            len(records) == 1
            and records[0]["name"] == ".rela" + k.section
            and records[0]["size"] == 120
            and records[0]["entsize"] == 12,
            "dictionary relocation extent",
        )
        rel = records[0]
        slots = spec[METHODS[k.name][0]]
        for i, (at, info, addend) in enumerate(struct.iter_unpack("<IIi", image.payload(rel))):
            name = slots[i]["provider"]
            require(name in targets, "missing C function " + name)
            target = targets[name]
            require(
                0 < target["shndx"] < len(image.sections)
                and image.sections[target["shndx"]]["flags"] & 6 == 6
                and target["size"] > 0,
                "method must come from code",
            )
            require(
                at == k.address + 4 * i
                and info & 255 == 2
                and info >> 8 == target["index"]
                and rel["link"] == target["table"]
                and addend == 0,
                "dictionary provider relocation " + name,
            )
            require(
                struct.unpack_from("<I", payload, 4 * i)[0] == target["value"],
                "dictionary pointer value " + name,
            )
        result.extend(payload)
    return bytes(result)


def split(elf, binary, spec, objcopy, remove=()):
    payload = extract(elf.read_bytes(), spec)
    # --strip-all affects the flat binary copy only. Keep all ELF relocation
    # records in place. The four low sections occupy a separate load range.
    subprocess.run(
        [
            objcopy,
            "--strip-all",
            *remove,
            *["--remove-section=" + k.section for k in TABLES],
            "-O",
            "binary",
            elf,
            binary,
        ],
        check=True,
    )
    fragment = elf.with_name(FILENAME)
    fragment.write_bytes(payload)
    return dict(
        file=fragment.name,
        address=hex(TABLES[0].address),
        bytes=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(),
        providers=len(payload) // 4,
    )


def compare(out, spec, body, base, contract):
    payload = (out / "C" / FILENAME).read_bytes()
    at = TABLES[0].address - base
    require(
        at >= 0
        and len(payload) == 160
        and body[at : at + 160] == payload
        and contract
        == dict(
            file=FILENAME,
            address=hex(TABLES[0].address),
            bytes=160,
            sha256=hashlib.sha256(payload).hexdigest(),
            providers=40,
        ),
        "dictionary C probe and full image disagree",
    )
    require(
        extract((out / "system-C.elf").read_bytes(), spec) == payload,
        "dictionary whole ELF and probe differ",
    )
    return contract
