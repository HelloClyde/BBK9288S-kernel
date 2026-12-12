# Source-only reconstruction support

`tools/config.py` now resides with the reconstruction tools and accepts the
private original kernel, QEMU and LLVM paths from environment variables.
There is no600 donor input. `tools/knl_format.py` contains only generic KNL
checksum/validation and C33 encoding primitives. `tools/rsp_transport.py`
retains the tested RSP framing/chunk/register operations and a stopped-call
adapter with only explicit handlers; its old implicit SD boundary is removed.

No `firmware-600` directory, alpha builder or captured model signature is
required. Standard native/subsystem/C builds, typed/stack/metadata and ordinary
runtime family tools use these neutral modules. They still need the fixed
external proprietary kernel, toolchain/QEMU and, for SDK checks, external SDK.
PEN/model/font tests require separately supplied private inputs as documented.

Three old UI/relocation harnesses and stage2/3/4 packaging CLI bodies are
explicitly unavailable. Their original historical source is retained under
`archive/unsupported` as inactive `.py.txt`; the old commands fail with an
explanation. They are not silently reported as passing. Static observer and
rollback tests retain their original assertions against archived source or
unchanged neutral helpers. No product C, ASM, headers or profiles were edited.

Generated build images, native extracts and test executables stay under
ignored `build/`; they must not be committed as original-source payloads.
