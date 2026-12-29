# Verify ROS registry reads

In firmware-rebuild, after a build, run the following command with the checked ELF, its opcode map and its installed kernel.

    python -B tools/ros_registry_reads.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out ros-reads.json

Choose a new output file for each invocation. For the alternate layout switch all three inputs to system-moved. For the reduced image give its new.elf and guest-only.knl with the corresponding layout's opcode map. For C/C-probe.elf omit --kernel to get an ELF-only report.

The table check in ros_roots.py establishes the C object definitions and the selected RAM banks. This tool checks known consumers of all 38 slots. It verifies 40 load sequences, since each timer definition uses two branches. It requires complete C33 absolute relocation triples with the expected symbol, offset and addend. Distinct slots can refer to the same RAM object, so a value check alone could miss a wrong selection.

The interleaved instructions and registers reflect this compilation. When a sequence changes, review the new ELF and recheck both layouts before revising SITES. A successful report covers static references only. It does not establish application behavior, IRQ timing, stack availability or hardware operation.
