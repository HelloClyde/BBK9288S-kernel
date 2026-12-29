# Playback task stack requirements

Use the normal build inputs with dependency versions from the same source tree.
Run this from the firmware-rebuild directory after a linked build.

~~~text
python -B tools/audio_task_window.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out playback.json
~~~

The report covers the synchronous audio worker and one normal interrupt.
It checks the linked calls from reset through task start, the full bytes of
the task setup and context restore routines after verifying relocatable
operands, the audio vector and NAND call graphs, and all 17 regular IRQs.
It checks for fixed RAM objects, loaded sections and resolved relocations
between the boot addresses passed for the idle and audio tasks.

The factory task interface receives a stack top, with no capacity argument.
The idle and audio tops are 0x02283280 and 0x02286280. Their 12288-byte
separation gives an address comparison only. It provides no ownership
contract. The task table records the initial frame at 0x02286230. The first
RETI restores SP to 0x02286280 before the worker starts. The report takes
the maximum of the initial frame and subsequent task use. It keeps the
separate ROS IRQ bank out of the task count.

| Playback case | Synchronous bytes | With one regular IRQ | Lowest SP with IRQ |
| --- | ---: | ---: | --- |
| Non-MIX without client callbacks | 4016 | 5188 | 0x02284e3c |
| Exclusive built-in MOpen route | 2932 | 4104 | 0x02285278 |

These are conditional bounds for the reviewed code. Recompute them after
source, toolchain or layout changes. An interrupt may add up to 1172 bytes on
the current task stack. A separate ROS interrupt bank can require 72 bytes.
The current non-MIX bound includes the MP3 reader and a filesystem path
through a dirty FAT sector. The MIX bound includes MixerData and MixerFinished.
It assumes an intact stream of type 7 and no client lyric handler. Both cases
require valid stream and filesystem state, the analyzed hardware vectors,
and a valid installed NAND configuration.

The lower SP comparison is useful for checking a separately documented
reservation. Neither the comparison nor the absence of known fixed objects
establishes such a reservation. No claim is made for computed addresses,
other tasks, new memory pools, concurrent DMA, nested interrupts, user
callbacks, reentrant operations, replaced methods or arbitrary recording.
