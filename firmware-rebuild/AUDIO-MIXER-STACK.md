# Stack bound for built-in mixer playback

Run this from the firmware-rebuild directory after a full build. Choose a new output path for each run.

    python -B tools/audio_mixer_stack.py --elf build/system-linked/system-C.elf --kernel build/system-linked/kernel-system-C.bin --opcodes build/system-linked/native/opcode-map.json.gz --out mixer-linked.json

For the alternate placement select system-moved for all three inputs. For a reduced image use the matching new.elf and guest-only.knl with the opcode map of the same placement. The tool needs the build's Python environment and assertions enabled.

The checker requires the original audio stack tool, the same 64 codec vectors, 52 physical call sites, valid startup task setup and the pinned code and RAM layout of the mixer. It checks the ELF relocations against installed instructions. It only assigns the data request and completion calls to MixerData and MixerFinished after checking the registration and dispatch paths.

The 2932-byte synchronous worker bound applies to playback on stream type 7 following a successful firmware MOpen, with valid unmodified records, no client-installed callbacks, no lyric handler and a valid NAND family and copy-back mode. The 32-byte worker calls RunPlayback with a 2900-byte bound including 660 bytes for completion. This conservatively charges the possible last-close hardware path. ReadMIX including the data callback needs 64 bytes. Each plan includes the limiting call path and negative checks. The widened all-codec number is a sensitivity check, outside the single-stream contract.

This analysis excludes opening-task depth, application callbacks, asynchronous changes, nested interrupts and overlay execution. It does not certify task stack capacity or whole-system safety. Use tools/audio_stack.py separately for its own non-mixer scope. Recheck the contract before updating a code signature or using the bound for another playback path.
