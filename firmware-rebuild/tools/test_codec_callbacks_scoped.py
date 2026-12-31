# SPDX-License-Identifier: Apache-2.0
"""Scoped Codec16 callback tests in three complete images, with owned inputs.

Default is static preparation only. --execute compiles a small real typed
caller and launches the fixed private guests. This driver does not restore
AudioOpen, the vector writer, the audio worker or complete codec lifetimes.
BBK9288S_* paths override repository-relative .deps defaults.
"""
import source_tree
from pathlib import Path
import argparse, hashlib, importlib, json, os, struct, subprocess, sys
sys.dont_write_bytecode = True
import ram_only_guest as RAM
PROFILE_SHA = '8a131f37ace5c6f7ac778cf65d27a89a36f3da5bbfdf2142df8b8f5cc2f6b13e'
CODE = 41680896
OUTBUF = 40943616
HEAP = 38797568
HEAP_END = 40763136
HSH = lambda b: hashlib.sha256(b).hexdigest()
W = lambda *v: struct.pack('<' + 'I' * len(v), *(x & 4294967295 for x in v))
defs = [('MP3', 36805336, 4), ('ASF', 36805436, 4), ('MID', 36805476, 4), ('WAV', 36805536, 4), ('PCM', 36805396, 0), ('ADP', 36805576, 4), ('BLM', 36805616, 4), ('MIX', 36805660, 0)]

def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

def checked_profile(source):
    path = source / 'firmware-rebuild/profiles/system-c-recovery-9288s.json'
    spec = read(path)
    assert len(spec['functions']) == 1741 and HSH(path.read_bytes()) == PROFILE_SHA, 'requires exact C1741 profile'
    return spec

def checked_build_receipt(path, source):
    """Accept completed unified8, fresh11 or direct-publication11 receipt.
    Relative source/log paths in published receipts are relative to --source.
    """
    path = (path if path.is_absolute() else source / path).resolve()
    run = read(path)
    result = run['result']
    unified = result.startswith('PASS_C1741_UNIFIED_')
    fresh = result == 'PASS_C1741_SOURCEZIP_FRESH_EIGHT_GATES_ALL_BINARY_PRODUCTS_EXACT_NOT_NEW_FS_RUNTIME'
    direct = result == 'PASS_DIRECT_STANDALONE_C1741_PUBLICATION_EIGHT_GATES_AUDIO_SDK_MAIN_MOVED_ALL806_TARGET_PRODUCTS_EXACT'
    assert unified or fresh or direct, 'a completed C1741 unified/fresh/direct-publication receipt is required'
    recorded = Path(run['source'])
    recorded = recorded if recorded.is_absolute() else source / recorded
    assert recorded.resolve() == source, 'build receipt belongs to another source tree'
    assert run['profile_sha256'] == PROFILE_SHA
    labels = ['main', 'typed', 'own-stack', 'metadata', 'ROS-audit', 'Open-contracts', 'Count-contracts', 'moved']
    rows = run['steps']
    expected = ['fresh-native-and-opcode-qualification', 'fresh-subsystems', 'fresh-compatibility'] + labels if fresh else ['fresh-opcodes', 'subsystems', *labels[:-1], 'Audio-SDK', 'moved'] if direct else labels
    assert [r['label'] for r in rows] == expected, 'wrong build-gate schema/order'
    for row in rows:
        path = Path(row['log'])
        path = path if path.is_absolute() else source / path
        digest = row.get('sha256') or row.get('log_sha256')
        assert row['exit'] == 0 and digest and (HSH(path.read_bytes()) == digest), 'build log missing/changed'
    if direct:
        assert run['products_exact'] == 806 and run['product_files_exact'] == run['product_inputs_after_unchanged'] == 555
        assert run['old_compiled_objects_or_opcodes_reused'] is False and run['error'] is None
        assert set(run['comparisons']) == {'system-linked', 'system-moved'}
        for row in run['comparisons'].values():
            assert row['target_products'] == 403 and row['C_objects'] == 358 and (row['all_exact'] is True) and (row['extra_qualification_diagnostics'] == 1)
        diagnostics = run['additional_diagnostic_objects']
        assert len(diagnostics) == 2 and {r['role'] for r in diagnostics} == {'system-linked', 'system-moved'}
        for row in diagnostics:
            assert row['path'] == 'native/opcode-probe.o' and row['text_exact_all_unsigned_halfwords'] is True
            path = source / 'firmware-rebuild/build' / row['role'] / row['path']
            assert HSH(path.read_bytes()) == row['sha256'], 'qualified extra diagnostic object changed'
    return run

def execute(args, SOURCE, spec):
    OUT = args.out.resolve()
    os.environ.update(BBK_MSGBOX_TEST_SOURCE=str(SOURCE), BBK_MSGBOX_PROOF_ROOT=str(OUT.parent), PYTHONDONTWRITEBYTECODE='1')
    defaults = {'BBK9288S_SOURCE': SOURCE / '.deps/inputs/9288s-kernel.bin', 'BBK9288S_TOOLCHAIN': SOURCE / '.deps/toolchain', 'BBK9288S_QEMU': SOURCE / '.deps/qemu/qemu-system-s1c33.exe', 'BBK9288S_SDK_INCLUDE': SOURCE / '.deps/inputs/pinned-sdk-Down_Include'}
    for name, value in defaults.items():
        os.environ.setdefault(name, str(value))
    sys.path.insert(0, str(SOURCE / 'firmware-rebuild/tools'))
    import messagebox_integration_harness as D
    from test_messagebox_natural import NaturalRemote
    from test_dictionary_selector_actual import WholeImages, full_image_identity
    from oracle_provider_aliases import original_provider_symbols, selected_C_provider_symbols, expand_provider_aliases
    from initialized_data_state import run_initialized_data
    from guest_cleanup import cleanup_resources, finish_cleanup
    from timeout_observer import install
    from c33_link_relocations import repair
    from c33_assembly import symbols
    assert D.S.resolve() == SOURCE, 'cached harness belongs to another source tree'
    receipt = args.build_receipt or SOURCE / 'firmware-rebuild/build/unified-build-validation.json'
    checked_build_receipt(receipt, SOURCE)
    images = [D.config.SOURCE, D.F / 'build/system-linked/kernel-system-C.bin', D.F / 'build/system-moved/kernel-system-C.bin']
    modules = [None, *[read(D.F / 'build' / x / 'C/C-probe.json') for x in ('system-linked', 'system-moved')]]
    for name in ('system-linked', 'system-moved'):
        folder = D.F / 'build' / name
        m = read(folder / 'system-C-build-validation.json')
        assert m['C_profile_sha256'] == PROFILE_SHA and HSH((folder / 'kernel-system-C.bin').read_bytes()) == m['output_sha256']
        assert m['typed_codec_close_status_ordinary_C_proof']['result'] == 'PASS_CODEC16_ACTUAL_OBJECT_AND_BOTH_ELFS_ORDINARY_C_OWNERS_EXACT_BYTES_AND_REAL_DIRECT_CALLS_NOT_RUNTIME'
        for source, digest in m['C_sources_sha256'].items():
            assert HSH((source_tree.sources(D.F / 'src').file(source)).read_bytes()) == digest, 'stale compiled source: ' + source
        for header, digest in m['C_headers_sha256'].items():
            assert HSH((source_tree.sources(D.F / 'src').file(header)).read_bytes()) == digest, 'stale compiled header: ' + header
        for data, digest in m['C_data_sources_sha256'].items():
            assert HSH((source_tree.sources(D.F / 'src').file(data)).read_bytes()) == digest, 'stale C data: ' + data
    ns = [original_provider_symbols(spec), *[selected_C_provider_symbols(spec, {**m['symbols'], **m.get('CPU_labels', {}), **m.get('C_support', {})}) for m in modules[1:]]]
    ns = [expand_provider_aliases(spec, n) for n in ns]
    RAM.checked_DLLs(D.config.QEMU)
    assert HSH(D.config.QEMU.read_bytes()) == RAM.QEMU and HSH(D.config.SOURCE.read_bytes()) == RAM.ORIGINAL
    assert HSH((D.config.TOOLCHAIN / 'clang.exe').read_bytes()) == RAM.CLANG
    plan = RAM.check_output_path(OUT)
    out = RAM.claim_output_path(OUT, plan)
    source = out / 'caller.c'
    source.write_text('typedef int(*Close)(int);typedef int(*Status)(int,void*);\n_Static_assert(sizeof(int)==4&&sizeof(void*)==4,"C33 actual callback ABI");\n__attribute__((used,noinline)) int codec_test_invoke(unsigned kind,unsigned target,int h,void*out){\nif(kind==1)return((Close)target)(h);return((Status)target)(h,out);}\n')
    tc = D.config.TOOLCHAIN
    obj = out / 'caller.o'
    elf = out / 'caller.elf'
    binary = out / 'caller.bin'
    ld = out / 'caller.ld'
    ld.write_text('ENTRY(codec_test_invoke) SECTIONS { . = ' + hex(CODE) + '; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no private globals") ASSERT(. < ' + hex(CODE + 4096) + ',"code lease") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n')
    for label, command in [('compile', [str(tc / 'clang.exe'), '--target=s1c33-none-elf', '-Oz', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-Werror', '-c', str(source), '-o', str(obj)]), ('link', [str(tc / 'ld.lld.exe'), '--emit-relocs', '-T', str(ld), str(obj), '-o', str(elf)])]:
        p = subprocess.run(command, capture_output=True)
        (out / (label + '.log')).write_bytes(p.stdout + p.stderr)
        assert p.returncode == 0, p.stderr.decode(errors='replace')
    repair(elf)
    subprocess.run([str(tc / 'llvm-objcopy.exe'), '-O', 'binary', str(elf), str(binary)], check=True, capture_output=True)
    entry = symbols(elf, tc / 'llvm-readelf.exe')['codec_test_invoke']
    code = binary.read_bytes()
    assert len(code) < 4096
    Guest = RAM.make_guest_class(D)
    gs = []
    owner = None
    handles = []
    leases = []
    allrows = []
    primary = None
    errors = []
    pending = False
    restored = False
    image_after = False
    try:
        for i, image in enumerate(images):
            g = Guest(image, out, ('factory', 'main', 'moved')[i])
            gs.append(g)
            g.initialized_data_module = modules[i]
            g.void_entries = {ns[i][f['name']] for f in spec['functions'] if f.get('return') == 'void'}
            RAM.save(out, 'launch-' + str(i) + '.json', g.launch_contract)
        RAM.save(out, 'whole-before.json', full_image_identity(gs, images, modules, ns, spec, initial=True))
        owner = WholeImages(gs, images, modules, ns, spec)
        RAM.save(out, 'owner-before.json', owner.verify(ns))
        for i, g in enumerate(gs):
            raw = g.remote
            raw.sock.settimeout(60)
            handles.append(install(g, out / 'timeout-state', str(i), implementation=i))
            r = NaturalRemote(raw)
            r.failure = out / ('forbidden-entry-' + str(i) + '.json')
            g.remote = r
            if i:
                r.guards({int(f['start'], 16) for f in spec['functions']})
            for value in spec['imports'].values():
                r.negative.add(int(value, 16))
                r.add(int(value, 16))
            arities = {**{'native_codec_' + op + codec: 1 if op == 'Close' else 2 for codec, _, _ in defs for op in ('Close', 'Status')}, 'native_runtime_memcpy': 3, 'native_fs_dma_copy': 3, 'native_runtime_free': 1}
            for name in arities:
                r.positive[ns[i][name]] = name
                r.add(ns[i][name])
            ranges = [(CODE, 4096), (OUTBUF - 32, 256), (41926656, 12356), (36804784, 4), *[(table, 40) for _, table, _ in defs]]
            saved = [(a, r.read(a, n)) for a, n in ranges]
            leases.append((r, saved))
            r.write(CODE, code)
            assert r.read(CODE, len(code)) == code
            RAM.save(out, 'data-producer-' + str(i) + '.json', run_initialized_data(g, ns[i], spec, modules[i], 0 if i == 0 else 1))

            def call(name, arguments=()):
                value, events = g.run(ns[i][name], list(arguments))
                assert not events
                return value
            call('native_ros_sys_ini')
            assert call('native_ros_unl_cpu') == 0
            assert call('native_heap_init', (HEAP, HEAP_END)) == 0
            baseline = r.read(36808592, 20)
            sem_address = int(spec['fixed_RAM_objects']['native_ros_semaphores']['address'], 16)
            semaphores_before = r.read(sem_address, 8 * 12)
            RAM.save(out, 'allocator-baseline-' + str(i) + '.json', dict(heap20=baseline.hex(), semaphores=semaphores_before.hex(), semaphore_producer='actual native_ros_sys_ini, no host semaphore seed'))
            rows = []
            allocations = []

            def allocate_context():
                context = call('native_runtime_malloc', (128,))
                allocations.append(dict(address=context, after21=g.last_regs))
                RAM.save(out, 'allocations-' + str(i) + '.json', allocations)
                assert HEAP <= context and context + 128 <= HEAP_END, ('actual allocation outside test arena', i, hex(context))
                return context

            def callback(codec, op, handle, table, offset, context=0, unaligned=0):
                name = 'native_codec_' + op + codec
                slot = table + handle * 4 if handle in (0, 9) else None
                if slot is not None:
                    r.write(slot, W(context))
                r.write(36804784, W(2779096485))
                r.write(OUTBUF - 32, b'\xa5' * 256)
                context_before = r.read(context, 128) if context and op == 'Status' else None
                start = len(r.real_entries)
                result, events = g.run(entry, [1 if op == 'Close' else 0, ns[i][name], handle, OUTBUF + unaligned])
                assert not events
                entries = [dict(function=e['function'], args=e['args'][:arities[e['function']]]) for e in r.real_entries[start:]]
                assert entries and entries[0]['function'] == name
                assert not g.last_regs[17] & 16
                error = int.from_bytes(r.read(36804784, 4), 'little')
                outbytes = r.read(OUTBUF - 32, 256)
                good = bool(context)
                assert result == (1 if good else 0) and error == (2779096485 if good else 4), (i, name, handle, result, error)
                if good and op == 'Status':
                    want = context_before[offset:offset + 64]
                    expected = bytearray(b'\xa5' * 256)
                    expected[32 + unaligned:96 + unaligned] = want
                    assert outbytes == expected
                    assert r.read(context, 128) == context_before, 'Status changed its source context'
                    expected_callee = 'native_fs_dma_copy' if codec == 'PCM' else 'native_runtime_memcpy'
                    assert entries[1:] == [dict(function=expected_callee, args=[OUTBUF + unaligned, context + offset, 64])]
                elif good:
                    assert r.read(slot, 4) == W(0) and entries[1:] == [dict(function='native_runtime_free', args=[context])]
                else:
                    assert entries == [dict(function=name, args=[handle] if op == 'Close' else [handle, OUTBUF + unaligned])]
                row = dict(codec=codec, operation=op, handle=handle, context_owned=good, output_alignment=unaligned, result=result, error=error, output=outbytes.hex() if op == 'Status' else None, actual_entries=entries)
                rows.append(row)
                RAM.save(out, 'partial-' + str(i) + '.json', rows)
            for codec, table, offset in defs:
                for op in ('Close', 'Status'):
                    for handle in (10, 2147483647, 0, 9):
                        callback(codec, op, handle, table, offset)
                for handle in (0, 9):
                    for unaligned in (0, 1):
                        context = allocate_context()
                        r.write(context, bytes((n * 13 + table + handle & 255 for n in range(128))))
                        callback(codec, 'Status', handle, table, offset, context, unaligned)
                        r.write(table + handle * 4, W(0))
                        call('native_runtime_free', (context,))
                        assert r.read(36808592, 20) == baseline
                        assert r.read(sem_address, 8 * 12) == semaphores_before
            for codec, table, offset in defs:
                if codec not in ('PCM', 'MIX', 'MP3'):
                    continue
                for handle in (0, 9):
                    context = allocate_context()
                    r.write(context, b'\x00' * 128)
                    if codec == 'MP3':
                        r.write(context + 88, W(1))
                    callback(codec, 'Close', handle, table, offset, context)
                    assert r.read(36808592, 20) == baseline
                    assert r.read(sem_address, 8 * 12) == semaphores_before
            assert len(rows) == 102
            allrows.append(rows)
            RAM.save(out, 'role-' + str(i) + '.json', rows)
        assert allrows[0] == allrows[1] == allrows[2]
        pending = True
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            for r, saved in reversed(leases):
                for at, data in reversed(saved):
                    r.write(at, data)
                    assert r.read(at, len(data)) == data
            restored = True
            if owner:
                RAM.save(out, 'owner-after.json', owner.verify(ns))
                RAM.save(out, 'whole-after.json', full_image_identity(gs, images, modules, ns, spec, initial=False))
                image_after = True
        except BaseException as error:
            errors.append(dict(kind='lease-or-code-owner', error=repr(error)))
        cleanup = cleanup_resources(handles=handles, ownership=owner, guests=gs)
        errors += cleanup
        irq = {role: (out / (role + '-IRQ.log')).read_bytes() == b'' for role in ('factory', 'main', 'moved') if (out / (role + '-IRQ.log')).exists()}
        empty_cwd = {role: not any((out / (role + '-empty-cwd')).iterdir()) for role in ('factory', 'main', 'moved') if (out / (role + '-empty-cwd')).exists()}
        passed = pending and primary is None and (not errors) and restored and image_after and (len(irq) == 3) and all(irq.values()) and (len(empty_cwd) == 3) and all(empty_cwd.values()) and (HSH(D.config.SOURCE.read_bytes()) == RAM.ORIGINAL)
        RAM.save(out, 'validation.json', dict(result='PASS_CODEC16_TEST_OWNED_INPUTS_THREE_WHOLE_IMAGES_306_CASES_SCOPED' if passed else 'FAIL_PRESERVED', cases_per_role=[len(x) for x in allrows], new16_guard_entries_covered=True if passed else None, successful_Status_all8=True if passed else None, successful_Close_domains_planned=['PCM', 'MIX', 'MP3 external-source'], AudioOpen_or_worker_lifecycle_accepted=False, negative_handles_runtime_accepted=False, physical_hardware=False, ordinary_result_or_PC_replacements=False, caller_leases_restored=restored, whole_code_and_owner_after=image_after, IRQ_empty=irq, empty_cwd_after=empty_cwd, resources_disposed=not cleanup, original_input_unchanged=HSH(D.config.SOURCE.read_bytes()) == RAM.ORIGINAL, primary=None if primary is None else repr(primary), cleanup_errors=errors, driver_sha256=HSH(Path(__file__).read_bytes()), profile_sha256=PROFILE_SHA, whole_system_C_complete=False))
        finish_cleanup(errors, primary)
        if not passed and primary is None:
            raise AssertionError('terminal postcondition failure; evidence retained')
    print(json.dumps(dict(result='CODEC16_SCOPED_RUN_COMPLETED', output=str(out))))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='C1741 repository root containing firmware-rebuild')
    parser.add_argument('--out', type=Path, required=True, help='new owned run directory; recommended C temporary BBK9288S-PhysicalMMIO-* path')
    parser.add_argument('--build-receipt', type=Path, help='completed unified8/fresh11/direct-publication11 receipt; default firmware-rebuild/build/unified-build-validation.json')
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    source = args.source.resolve()
    spec = checked_profile(source)
    RAM.check_output_path(args.out)
    if not args.execute:
        print(json.dumps(dict(result='PREPARED_PORTABLE_CODEC16_SCOPED_DRIVER_NOT_EXECUTED', source=str(source), output=str(args.out), profile_sha256=PROFILE_SHA, callback_entries=16, cases_per_role=102, successful_Status=32, successful_Close=6, test_owned_inputs=True, compiler=False, linker=False, VM=False, AudioOpen_worker_lifecycle=False, portable_driver_runtime_revalidated=False)))
        return
    execute(args, source, spec)
if __name__ == '__main__':
    main()
