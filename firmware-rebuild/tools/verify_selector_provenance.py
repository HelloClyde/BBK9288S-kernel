"""Read-only postprocessing of the completed selector chronology; never runs a VM.

The optional comparison is an explicitly separate typed-identity projection.
It does not change a raw byte, test, validation, or the strict FAIL result.
In particular decoded packed-store coverage cannot exclude same-value external
writes. All causal claims below are limited to the observed writer closure.
"""
import source_tree
import sys
sys.dont_write_bytecode = True
import argparse
import bisect
import collections
import copy
import gzip
import hashlib
import json
from pathlib import Path
import struct

DEFAULT_FIRMWARE_ROOT = Path(__file__).resolve().parents[1]
FIELDS = (0x229376c, 0x22937f0)
HEAP, HEAP_BYTES, GUI = 0x2720000, 0x10000, 0x2292500
CALLBACKS = ('native_gui_help_Proc', 'native_dictionary_SourceSelectorProc')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    if path.suffix == '.gz':
        with gzip.open(path, 'rt', encoding='utf-8') as s:
            return json.load(s)
    return json.loads(path.read_text(encoding='utf-8'))

def enc(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()

def word(data, at=0):
    return struct.unpack_from('<I', data, at)[0]

def flatten(rows):
    result = {}
    for row in rows:
        for checkpoint in row['checkpoints']:
            key = (row['scenario'], checkpoint['raw']['phase'])
            assert key not in result, ('duplicate scenario/phase checkpoint', key)
            result[key] = checkpoint
    return result

def recorded_path(text, context, override=None):
    """Resolve an explicitly relocated input or a file recorded by the run.

    A colocated basename fallback supports moving the completed wrapper/log
    together. Every selected file is still checked against its recorded hash.
    """
    if override is not None:
        return override.resolve(strict=True)
    recorded = Path(text)
    choices = [recorded, context/recorded.name]
    if not recorded.is_absolute():
        choices.insert(0, context/recorded)
    for choice in choices:
        if choice.is_file():
            return choice.resolve(strict=True)
    raise FileNotFoundError('recorded input missing; supply explicit relocation: '+str(text))

def differences(rows):
    result = []
    for key in rows[0]:
        vals = [r[key] for r in rows]
        if vals[0] == vals[1] == vals[2]:
            continue
        if isinstance(vals[0], str):
            data = [bytes.fromhex(v) for v in vals]
            offsets = [i for i in range(0, len(data[0]), 4)
                       if len({x[i:i+4] for x in data}) != 1]
            result.append(dict(region=key, word_offsets=offsets,
                differing_bytes=sum(len({x[i] for x in data}) != 1 for i in range(len(data[0]))),
                values=[[word(x, i) for x in data] for i in offsets]))
        else:
            result.append(dict(field=key, values=vals))
    return result

def allocator(raw, address):
    controls = list(struct.unpack('<5I', bytes.fromhex(raw['heap_globals'])))
    start, high, end, low, count = controls
    assert count <= HEAP_BYTES//8 and HEAP <= high <= HEAP+HEAP_BYTES
    heap = bytes.fromhex(raw['private_heap'])
    found = []
    for j in range(count):
        at = high-8*(j+1)
        assert HEAP <= at <= HEAP+HEAP_BYTES-8
        base, flags = struct.unpack_from('<2I', heap, at-HEAP)
        length = flags & ~1
        if base <= address < base+length:
            found.append(dict(index=j, table_address=at, data=base,
                size_flags=flags, bytes=length, allocated=bool(flags&1), exact_base=base==address))
    assert len(found) <= 1
    return dict(allocator_controls=controls, record=found[0] if found else None,
                address=address, status='record_found' if found else 'no_containing_record',
                source='fresh checkpoint heap_globals plus all current native_heap_record8 entries')

def brief_dma(row):
    data = bytes.fromhex(row['input'])
    assert len(data) == row['bytes']
    return dict(destination=row['destination'], bytes=row['bytes'], flags=row['flags'],
                input_hex=row['input'], input_sha256=sha(data),
                complete_before_return=row['complete_before_return'])

class Role:
    def __init__(self, number, base, pointers):
        self.number, self.base, self.pointers = number, base, pointers
        self.rows = load(base/f'implementation-{number}.json.gz')
        self.chron = load(base/f'chronology-{number}.json.gz')
        self.ledger = load(base/f'packed-lifetimes-{number}.json.gz')
        self.cps = flatten(self.rows)
        self.events = self.chron['events']
        self.index = {e['seq']: e for e in self.events}
        assert len(self.index) == len(self.events)
        assert list(self.index) == sorted(self.index)
        assert self.chron['no_register_or_PC_or_result_backfill']
        assert not self.chron['new_projection_or_mask']
        assert not self.chron['global_last_writer_proved']
        assert not self.chron['data_watchpoint_stop_semantics_assumed']
        assert not self.chron['store_site_plan']['gaps']
        assert not self.chron['pending_return_spans'] and not self.chron['active_blit_spans']
        assert not self.ledger['safety'] or all(isinstance(x, dict) for x in self.ledger['safety'])
        assert self.ledger['no_normalizations_applied']
        self.writes = {field: [] for field in FIELDS}
        self.transitions = {field: [] for field in FIELDS}
        self.blits, self.blit_returns, self.blit_dmas = {}, {}, collections.defaultdict(list)
        self.dmas, self.completed, self.retired = {}, {}, {}
        self.owner_entries = {}
        self.create_returns, self.lifecycle = {}, collections.defaultdict(list)
        self.function_ordinals, self.blit_ordinals = {}, {}
        counters = collections.Counter()
        active = []
        for e in self.events:
            seq, kind = e['seq'], e['kind']
            case = e['case'].get('scenario')
            if kind in ('PACKED_STORE_AFTER', 'EXISTING_HOST_INPUT_WRITE'):
                self.writes[e['field']].append(seq)
            if kind == 'UNATTRIBUTED_FIELD_TRANSITION':
                self.transitions[e['field']].append(seq)
            if kind == 'BLIT_ENTRY':
                counters[case, 'blit'] += 1
                self.blit_ordinals[seq] = counters[case, 'blit']
                self.blits[seq] = e
                active.append(seq)
            elif kind == 'BLIT_RETURN':
                self.blit_returns[e['entry_event']] = seq
                active.remove(e['entry_event'])
            elif kind == 'PACKED_BODY_ENTRY':
                fn = e['function']
                counters[case, fn] += 1
                self.function_ordinals[seq] = counters[case, fn]
                if fn in ('native_gui_packed2_SolidRow', 'native_gui_packed2_PutBox'):
                    owner = e['counts']['retired']+e['counts']['active_frames']-1
                    assert owner not in self.owner_entries
                    self.owner_entries[owner] = e
                if fn == 'native_gui_hw_CopyBytes':
                    family = 'owned' if e['counts']['active_frames'] else 'external'
                    idx = e['counts'][family+'_DMA']-1
                    row = self.ledger['DMA' if family=='owned' else 'external_DMA'][idx]
                    assert all(e[k] == row[k] for k in ('source', 'destination', 'bytes', 'flags'))
                    assert (family, idx) not in self.dmas
                    self.dmas[family, idx] = dict(event=e, row=row, case_ordinal=self.function_ordinals[seq])
                    for span in active:
                        self.blit_dmas[span].append((family, idx))
            elif kind == 'PACKED_RETURN_OBSERVED':
                for family in ('owned', 'external'):
                    for idx in e[family+'_DMA_completed_now']:
                        assert (family, idx) not in self.completed
                        self.completed[family, idx] = seq
                for row in e['retired_now']:
                    assert row['id'] not in self.retired
                    self.retired[row['id']] = seq
            elif kind == 'MAIN_CREATE_RETURN' and 'window' in e:
                self.create_returns[e['entry_event']] = e
            elif kind in ('MAIN_DESTROY_RETURN', 'MAIN_CLEANUP_RETURN'):
                entry = self.index[e['entry_event']]
                self.lifecycle[entry['generation']].append(e)
        assert not active
        self.retired_rows = {r['id']: r for r in self.ledger['retired']}
        assert len(self.retired_rows) == len(self.ledger['retired'])
        assert len(self.dmas) == len(self.ledger['DMA'])+len(self.ledger['external_DMA'])
        assert len(self.completed) == len(self.dmas)

    def prefix(self, cp):
        d = cp['read_only_chronology']; seq = d['checkpoint_seq']; counts = d['counts']
        e = self.index[seq]
        assert e['kind'] == 'CHECKPOINT' and e['counts'] == counts and e['phase'] == cp['raw']['phase']
        assert not counts['active_frames'] and not counts['active_blit_spans']
        assert not d['active_owner_frames']
        answer = dict(checkpoint_seq=seq, counts=counts, complete_prefixes={})
        for family in ('owned', 'external'):
            n = counts[family+'_DMA']
            assert n == counts[family+'_DMA_completed']
            assert all(self.dmas[family, j]['event']['seq'] < self.completed[family, j] < seq
                       and self.dmas[family, j]['row']['complete_before_return'] for j in range(n))
            answer['complete_prefixes'][family] = dict(count=n,
                last_completion_seq=max((self.completed[family, j] for j in range(n)), default=None),
                all_submissions_and_actual_destination_completion_strictly_before_checkpoint=True)
        ids = [r['id'] for r in self.ledger['retired'][:counts['retired']]]
        assert all(self.retired[i] < seq and self.retired_rows[i]['retired_after_DMA_complete']
                   and self.retired_rows[i]['active_DMA'] == 0 for i in ids)
        answer['retired_prefix'] = dict(count=len(ids), last_retirement_seq=max((self.retired[i] for i in ids),default=None),
            all_frames_retired_after_actual_DMA_completion=True)
        return answer

    def source(self, cp, source):
        seq = cp['read_only_chronology']['checkpoint_seq']; field, value = source['field'], source['value']
        assert word(bytes.fromhex(cp['raw']['GUI_globals']), field-GUI) == value
        candidates = self.writes[field]
        latest = candidates[bisect.bisect_left(candidates, seq)-1]
        assert latest == source['last_observed_write_event']
        e = self.index[latest]; before = self.index[e['before_event']]
        assert e == source['last_observed_write'] and e['kind'] == 'PACKED_STORE_AFTER'
        assert before['kind'] == 'PACKED_STORE_BEFORE' and before['seq'] < e['seq'] < seq
        assert e['actual_store_verified'] and e['after'] == e['expected_store_value'] == before['value'] == value
        assert before['effective_address'] == field
        ins = e['instruction']; regs = before['registers21']
        assert ((regs[ins['base_register']]+ins['byte_offset']) & 0xffffffff) == field
        assert regs[ins['value_register']] == value
        steps = e['actual_CPU_steps']
        assert len(steps) == len(ins['EXT'])+1
        assert [s['before_PC'] for s in steps] == list(range(ins['address'], ins['end'], 2))
        assert [s['after_PC'] for s in steps] == list(range(ins['address']+2, ins['end']+2, 2))
        assert all(s['raw_stop'].startswith(('T05','S05')) for s in steps)
        gaps = [j for j in self.transitions[field] if latest < j < seq]
        assert not gaps and source['value_matches'] and not source['unattributed_transitions_since_write']
        context = e['source_context']; spans = context['active_blit_span_ids']
        assert spans
        span = spans[-1]; blit = self.blits[span]; ret = self.blit_returns[span]
        assert span < latest < ret < seq
        owners = []
        for frame in context['active_frame_matches']:
            oid = frame['id']; owner = self.retired_rows[oid]; entry = self.owner_entries[oid]
            assert entry['seq'] < span < latest < self.retired[oid] < seq
            assert all(frame[k] == owner[k] for k in ('entry_SP','frame_first','frame_end','temporary_bytes','owner_function'))
            assert value in owner['sources'] and frame['value_is_actual_Blit_source']
            assert frame['frame_first'] <= value and value+frame['temporary_bytes'] <= frame['frame_end']
            assert value == blit['source_argument'] and oid in blit['active_owner_ids']
            assert owner['retired_after_DMA_complete'] and not owner['active_DMA']
            # This byte evidence comes from the frozen observer's actual Blit
            # input read/assertion, not a reconstruction of current freed RAM.
            pattern = None
            if owner['owner_function'] == 'native_gui_packed2_SolidRow':
                assert owner['temporary_bytes'] == 62 and owner['color'] in range(4)
                pattern = bytes([owner['color']*85])*62
            owners.append(dict(local_owner_id=oid, actual_entry_seq=entry['seq'],
                logical_owner_ordinal_in_case=self.function_ordinals[entry['seq']],
                owner_function=owner['owner_function'], frame_first=frame['frame_first'], frame_end=frame['frame_end'],
                actual_entry_SP=frame['entry_SP'], actual_source_argument=blit['source_argument'],
                temporary_bytes=owner['temporary_bytes'], source_offset_from_frame_first=value-frame['frame_first'],
                retirement_event=self.retired[oid], retired_prefix_index=next(i for i,r in enumerate(self.ledger['retired']) if r['id']==oid),
                full_62B_input_pattern_sha256=sha(pattern) if pattern is not None else None,
                pattern_evidence='frozen CopyRemote actual Blit read of all62 bytes, before CPU consumer; code evidence separately hashed' if pattern is not None else 'OPEN: no complete automatic-buffer snapshot',
                all_actual_submitted_DMA_completed_before_owner_return=True))
        dma_rows = []
        for family, idx in self.blit_dmas[span]:
            obj = self.dmas[family, idx]; hw = obj['event']; row = obj['row']
            assert span < hw['seq'] < self.completed[family,idx] < ret < seq
            assert idx < cp['read_only_chronology']['counts'][family+'_DMA_completed']
            dma_rows.append(dict(family=family, local_prefix_index=idx, actual_entry_seq=hw['seq'],
                logical_DMA_ordinal_in_case=obj['case_ordinal'], actual_source=row['source'],
                completion_event=self.completed[family,idx], **brief_dma(row)))
        relevant = [x for x in dma_rows if x['actual_source']==value and latest < x['actual_entry_seq']]
        if field == FIELDS[0]:
            assert relevant, 'actual dma_source producer must precede the actual matching hardware submission'
        if not owners:
            assert value == blit['source_argument'] or context['persistent_row_scratch']
        identity = dict(kind='observed packed source identity', scenario=blit['case']['scenario'],
            logical_Blit_ordinal=self.blit_ordinals[span], actual_Blit_arguments=blit['args'],
            source_relation='automatic_SolidRow62' if owners else 'persistent_row_scratch64' if context['persistent_row_scratch'] else 'exact_external_Blit_argument',
            # The C compiler places the same complete automatic object at a
            # different offset in its own frame (ROM8 versus C10 here). Keep
            # both physical placements in evidence, but identify the object
            # by its typed producer, actual start argument, full62B read, and
            # completed consumers. This does not project any stack bytes.
            owner=[dict(**{k:x[k] for k in ('owner_function','logical_owner_ordinal_in_case','temporary_bytes','full_62B_input_pattern_sha256')},
                        offset_within_actual_typed_object=0) for x in owners],
            DMA=[{k:x[k] for k in ('family','logical_DMA_ordinal_in_case','destination','bytes','flags','input_hex','input_sha256','complete_before_return')} for x in dma_rows])
        return dict(field=field, value=value, checkpoint_seq=seq, actual_store_seq=latest,
            actual_before_seq=before['seq'], instruction=ins, actual_CPU_steps=steps,
            before_value=e['before'], verified_after_value=e['after'],
            strictly_earlier_observed_last_write=True, value_matches_checkpoint=True,
            subsequent_unattributed_value_transitions=gaps, active_Blit_entry_seq=span,
            active_Blit_return_seq=ret, logical_Blit_ordinal=self.blit_ordinals[span],
            actual_Blit_source_argument=blit['source_argument'], actual_Blit_arguments=blit['args'],
            active_owner_frames_at_writer=owners, DMA_in_same_completed_Blit=dma_rows,
            matching_source_DMA_after_writer=len(relevant),
            role_independent_identity=identity, role_independent_identity_sha256=sha(enc(identity)),
            global_last_writer_proved=False,
            OPEN=['same-value arbitrary external writes are not excluded by decoded packed writer coverage'])

    def windows(self, cp):
        seq = cp['read_only_chronology']['checkpoint_seq']; raw = cp['raw']
        latest = {}
        for generation, ret in self.create_returns.items():
            if ret['seq'] < seq:
                latest[ret['window']] = (generation, ret)
        answer = []
        live_read = {r['generation']:r for r in cp['read_only_chronology']['live_or_destroyed_not_cleaned_main_windows']}
        for h, (generation, ret) in sorted(latest.items()):
            entry = self.index[generation]; descriptor = bytes.fromhex(entry['descriptor52'])
            assert len(descriptor)==52 and word(descriptor,24)==entry['callback24']==ret['callback116']
            assert ret['callback_producer_verified'] and ret['raw_R4']==h and ret['SP']==entry['entry_SP']+4
            lifecycle = [e for e in self.lifecycle[generation] if e['seq'] < seq]
            destroys = [e for e in lifecycle if e['kind']=='MAIN_DESTROY_RETURN' and e['raw_R4']==1]
            cleanup = [e for e in lifecycle if e['kind']=='MAIN_CLEANUP_RETURN']
            state = 'cleanup_returned' if cleanup else 'destroyed_not_cleaned' if destroys else 'created_live'
            alloc = allocator(raw,h); record = alloc['record']
            callback = word(bytes.fromhex(raw['private_heap']),h+116-HEAP)
            provider = next((n for n in CALLBACKS if self.pointers[n] == entry['callback24']),None)
            if state != 'cleanup_returned':
                observed = live_read[generation]
                assert observed['current_callback116']==callback and observed['allocator']['record']==record
                assert observed['status']==state and record and record['allocated'] and record['exact_base'] and record['bytes']==256
            else:
                assert generation not in live_read
                assert not record or not record['allocated'], 'retired callback address reused by a live allocation'
            for e in lifecycle:
                e0 = self.index[e['entry_event']]
                assert e0['generation']==generation and e0['window']==h and e0['seq']<e['seq']<seq
                assert e['SP']==e0['entry_SP']+4
            heap=bytes.fromhex(raw['private_heap'])
            hosted = dict(descriptor_host20=word(descriptor,20), current_owner_or_host184=word(heap,h+184-HEAP),
                current_main_host208=word(heap,h+208-HEAP), active_window=h==raw['window'])
            if state != 'cleanup_returned' and hosted['descriptor_host20']:
                # gui_main_window.c sets owner184=0 and common.next_sibling208
                # to MainWindow(create.host). A MainWin uses208 for its host.
                host=hosted['descriptor_host20']
                assert hosted['current_main_host208']==host
                chain=[];node=word(heap,host+212-HEAP)
                while node:
                    assert HEAP<=node<=HEAP+HEAP_BYTES-220 and node not in chain
                    chain.append(node);node=word(heap,node+216-HEAP)
                assert h in chain
                hosted['current_host_first_hosted212_chain_via_next216']=chain
            answer.append(dict(window=h, callback_field=h+116, local_generation=generation,
                create_entry_seq=generation, create_return_seq=ret['seq'], descriptor_address=entry['descriptor'],
                descriptor52=entry['descriptor52'], typed_callback24=entry['callback24'], actual_return_callback116=ret['callback116'],
                checkpoint_callback116=callback, provider=provider, provider_matches_actual_descriptor_and_return=bool(provider),
                status=state, destroy_returns=[e['seq'] for e in destroys], cleanup_returns=[e['seq'] for e in cleanup],
                allocator_at_checkpoint=alloc, hosted=hosted,
                current_value_still_matches_typed_create=callback==entry['callback24'],
                projection_scope='live typed hosted/main callback' if state!='cleanup_returned' else 'historical typed callback residue in currently unallocated storage; not a live dispatch target',
                OPEN=['no claim of a global callback-field write watch or absence of same-value writes']))
        return answer

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--proof',type=Path,required=True,help='completed observed proof directory; read only')
    ap.add_argument('--firmware-root',type=Path,default=DEFAULT_FIRMWARE_ROOT,help='firmware-rebuild root matching this completed proof')
    ap.add_argument('--out',type=Path,required=True,help='new JSON report outside the proof directory; existing files are refused')
    ap.add_argument('--terminal-result',type=Path,required=True,help='authoritative completed wrapper result JSON, including real exit code')
    ap.add_argument('--terminal-log',type=Path,help='relocated wrapper log; exact recorded SHA remains required')
    ap.add_argument('--original-image',type=Path,help='relocated original whole image; exact recorded SHA remains required')
    ap.add_argument('--baseline',type=Path,help='optional old implementation directory; extra sequence comparison only')
    args=ap.parse_args();base=args.proof.resolve(strict=True);F=args.firmware_root.resolve(strict=True)
    output=args.out.resolve();result_path=args.terminal_result.resolve(strict=True)
    assert base.is_dir() and F.is_dir()
    assert not output.exists(), 'report path must be new'
    assert not output.is_relative_to(base), 'completed proof directory is read only'
    terminal=load(result_path); assert terminal['result']=='FAIL_PRESERVED' and terminal['exit']==1
    files=[p for p in base.iterdir() if p.is_file()]
    cases=load(base/'inputs.json')['cases']
    assert cases and len(cases)==len(set(cases)) and all(isinstance(n,int) for n in cases)
    oldbase=args.baseline.resolve(strict=True) if args.baseline else None
    sdk_receipt=F/'build/dictionary-selector-SDK/validation.json'
    files += [result_path, sdk_receipt,F/'tools/test_dictionary_selector_observed.py',F/'tools/gui_fillbox_trace.py',source_tree.sources(F/'src').file('gui_packed_rows.c'),source_tree.sources(F/'src').file('native_gui_packed_rows.h'),
              source_tree.sources(F/'src').file('gui_main_window.c'),source_tree.sources(F/'src').file('gui_help.c'),source_tree.sources(F/'src').file('dictionary_source_selector.c'),F/'profiles/system-c-recovery-9288s.json']
    files += [F/'build'/d/'kernel-system-C.json' for d in ('system-linked','system-moved')]
    if oldbase is not None:
        files += [oldbase/f'implementation-{i}.json.gz' for i in range(3)]
    whole_before=load(base/'whole-images-before.json');whole_after=load(base/'whole-images-after.json')
    assert whole_before['profile_sha256']==whole_after['profile_sha256']
    assert len(whole_before['processes'])==len(whole_after['processes'])==3
    for before_image, after_image in zip(whole_before['processes'],whole_after['processes']):
        assert before_image['role']==after_image['role'] and before_image['kernel_sha256']==after_image['kernel_sha256']
        assert before_image['module_sha256']==after_image['module_sha256']
        assert before_image['complete_initial_image_compared']
        assert after_image['original_code_and_C_module_compared'] and not after_image['ROM_or_module_written']
        role=before_image['role']
        if role==0:
            image=recorded_path(before_image['actual_kernel_path'],base,args.original_image)
        else:
            image=F/'build'/('system-linked' if role==1 else 'system-moved')/'kernel-system-C.bin'
        assert sha(image.read_bytes())==before_image['kernel_sha256'];files.append(image)
    for owner in load(base/'module-ownership-after.json')['rows']:
        assert owner['immutable_original_ROM_extent_unchanged'] and owner['module_unchanged'] and not owner['ROM_vector_or_module_written_by_owner']
    log=recorded_path(terminal['log'],result_path.parent,args.terminal_log)
    files.append(log)
    before={str(p):sha(p.read_bytes()) for p in files}
    assert sha(log.read_bytes())==terminal['log_sha256']
    validation=load(base/'validation.json')
    assert [x['scenario'] for x in validation['cases']]==cases
    assert all(not x['raw_strict_equal'] and not x['exact_callback_projection_equal'] and x['normal_application_assertions_passed'] for x in validation['cases'])
    for n in ('whole-images-after.json','module-ownership-after.json','extra-lease.json'):
        assert (base/n).exists()
    for i in range(3):
        assert not load(base/f'observer-cleanup-{i}.json')['errors']
    profile=load(F/'profiles/system-c-recovery-9288s.json')
    assert before[str(F/'profiles/system-c-recovery-9288s.json')]==whole_before['profile_sha256']
    original={n:int(next(x['start'] for x in profile['functions'] if x['name']==n),0) for n in CALLBACKS}
    maps=[original]+[{n:int(load(F/'build'/d/'kernel-system-C.json')['symbols'][n],0) for n in CALLBACKS} for d in ('system-linked','system-moved')]
    roles=[Role(i,base,maps[i]) for i in range(3)]
    assert all(set(r.cps)==set(roles[0].cps) for r in roles)
    for r in roles:
        assert [row['scenario'] for row in r.rows]==cases
        assert len(r.cps)==sum(len(row['checkpoints']) for row in r.rows)
        assert all(row['checkpoints'] for row in r.rows)
        for cp in r.cps.values():
            assert [x['field'] for x in cp['read_only_chronology']['source_words']]==list(FIELDS)
    report=dict(result='READ_ONLY_SCOPED_TYPED_PROVENANCE_ANALYSIS_STRICT_FAIL_PRESERVED',
        authoritative_terminal=terminal, original_validation_unchanged=validation,
        completed_proof=str(base),firmware_root=str(F),terminal_result_path=str(result_path),
        no_VM_or_guest_or_test_source_changes=True,
        algorithm=['Use only event sequence strictly before each checkpoint, never cumulative global-last ledger address hits.',
          'Validate actual EXT/store steps, real register effective address/value and exact raw checkpoint source word.',
          'Join writer-active Blit and typed owner to per-checkpoint completed DMA/retired prefixes.',
          'Cross-role identity uses logical per-case Blit/DMA/owner ordinals and actual input bytes/ranges/completion; local IDs/sequence numbers are evidence only.',
          'Rebuild latest MainCreate52 generation from ordered entry/return and destroy/cleanup events, then independently parse each checkpoint allocator.',
          'Separate typed projection adds only proven sourcewords and typed current/historical callback116 locations to the existing saved projection. Raw and existing projection are retained unchanged.'],
        global_last_writer_proved=False,
        OPEN=['Arbitrary external writers, including value-preserving writes, are outside decoded packed writer closure.',
              'Retired callback identity is a historical producer attribution, not live heap ownership or proof no other writer touched freed storage.',
              'Physical IRQ/touch, full dictionary PFUN/lookup and whole-system C completeness are not tested.'],
        callback_provider_contract=dict(exact_function_type='int(int,int,unsigned,unsigned)',descriptor_bytes=52,descriptor_callback_offset=24,window_callback_offset=116,
            providers=[dict(name=n,original=maps[0][n],main=maps[1][n],moved=maps[2][n]) for n in CALLBACKS],
            source='named profile entries + linked symbols; actual descriptor/return producer observations, never a scan for pointer-looking words',
            genuine_SDK_type_gate_receipt=str(sdk_receipt),genuine_SDK_type_gate_sha256=before[str(sdk_receipt)]),
        roles=[], comparisons=[])
    details={}
    for r in roles:
        checkpoints=[]
        for key,cp in r.cps.items():
            sources=[r.source(cp,x) for x in cp['read_only_chronology']['source_words']]
            windows=r.windows(cp)
            row=dict(scenario=key[0],phase=key[1],prefix_proof=r.prefix(cp),source_words=sources,windows=windows)
            checkpoints.append(row); details[r.number,key]=row
        report['roles'].append(dict(role=r.number,event_count=len(r.events),event_kinds=dict(collections.Counter(e['kind'] for e in r.events)),
            store_coverage=r.chron['store_site_plan'], no_register_or_PC_or_result_backfill=r.chron['no_register_or_PC_or_result_backfill'],
            checkpoints=checkpoints,
            heap_count_after_each_TerminateGUI=[word(bytes.fromhex(x['heap_after_TerminateGUI']),16) for x in r.rows]))
    # Independent cross-role join of every actual HW submission. It deliberately
    # uses per-case logical invocation number rather than role-local owner IDs,
    # sequence numbers, return PCs, or physical automatic-source addresses.
    streams=[]
    for r in roles:
        stream={}
        for (family,idx),obj in r.dmas.items():
            e,row=obj['event'],obj['row'];key=(e['case']['scenario'],obj['case_ordinal'])
            assert key not in stream and e['seq']<r.completed[family,idx]
            source_relation=None
            if family=='owned':
                owner=r.retired_rows[row['owner']];entry=r.owner_entries[row['owner']]
                assert r.completed[family,idx]<r.retired[row['owner']]
                # Some CopyRow transfers read its persistent row scratch rather
                # than the caller's automatic object. Both are explicit ranges.
                source_relation=dict(owner_function=owner['owner_function'],
                    logical_owner_ordinal=r.function_ordinals[entry['seq']],temporary_bytes=owner['temporary_bytes'],
                    actual_source_relation='persistent_row_scratch64' if 0x22937a4<=row['source']<0x22937e4 else 'inside_actual_automatic_object',
                    source_offset= row['source']-0x22937a4 if 0x22937a4<=row['source']<0x22937e4 else row['source']-owner['sources'][0])
                if source_relation['actual_source_relation']=='inside_actual_automatic_object':
                    assert 0<=source_relation['source_offset'] and source_relation['source_offset']+row['bytes']<=owner['temporary_bytes']
            else:
                source_relation=dict(actual_source_relation='exact_external_or_persistent_address',address=row['source'])
            stream[key]=dict(family=family,source_relation=source_relation,**brief_dma(row))
        streams.append(stream)
    assert all(set(x)==set(streams[0]) for x in streams)
    unequal=[dict(scenario=k[0],logical_DMA_ordinal=k[1],values=[x[k] for x in streams]) for k in sorted(streams[0]) if not streams[0][k]==streams[1][k]==streams[2][k]]
    assert not unequal
    report['all_actual_DMA_stream_comparison']=dict(result='EXACT_OBSERVED_SUBMISSION_BYTES_AND_COMPLETION_EQUAL',
        logical_submissions_per_role=len(streams[0]),owned_submissions_per_role=len(roles[0].ledger['DMA']),
        external_submissions_per_role=len(roles[0].ledger['external_DMA']),
        submitted_bytes_per_role=sum(x['bytes'] for x in streams[0].values()),
        key='scenario + per-case actual hardware CopyBytes invocation ordinal; not sequence or owner-ID equality',
        compared='family, typed actual source range/offset, destination, length, flags, full input bytes, actual completion-before-return',
        independently_matched_stream_sha256=[sha(enc(sorted(((list(k),v) for k,v in x.items()),key=lambda x:x[0]))) for x in streams],
        actual_completion_within_owner_lifetime_required=True,unequal=unequal)
    for key in roles[0].cps:
        cps=[r.cps[key] for r in roles]; rows=[details[r.number,key] for r in roles]
        projected=[copy.deepcopy(cp['callback_identity_projection']) for cp in cps]
        additions=[]
        for field in FIELDS:
            proofs=[next(x for x in row['source_words'] if x['field']==field) for row in rows]
            assert len({p['role_independent_identity_sha256'] for p in proofs})==1
            canonical=proofs[0]['value']
            for i in range(3):
                data=bytearray.fromhex(projected[i]['GUI_globals']);struct.pack_into('<I',data,field-GUI,canonical);projected[i]['GUI_globals']=data.hex()
            additions.append(dict(field=field,kind='exact observed packed source identity',actual_values=[p['value'] for p in proofs],
                canonical_role0_address_used_only_as_identity_token=canonical,
                identity_sha256=proofs[0]['role_independent_identity_sha256'],
                local_store_events=[p['actual_store_seq'] for p in proofs],
                actual_frame_placements=[[dict(source_offset_from_frame_first=f['source_offset_from_frame_first'],frame_first=f['frame_first'],frame_end=f['frame_end']) for f in p['active_owner_frames_at_writer']] for p in proofs],
                identity_uses_typed_object_start_not_equal_physical_SP_offset=True,
                no_global_writer_claim=True))
        callbacks={w['callback_field'] for row in rows for w in row['windows'] if w['provider']}
        for field in sorted(callbacks):
            ws=[next(w for w in row['windows'] if w['callback_field']==field and w['provider']) for row in rows]
            assert len({(w['provider'],w['status'],w['hosted']['descriptor_host20']) for w in ws})==1
            assert all(w['current_value_still_matches_typed_create'] for w in ws)
            canonical=original[ws[0]['provider']]
            for i in range(3):
                data=bytearray.fromhex(projected[i]['private_heap']);struct.pack_into('<I',data,field-HEAP,canonical);projected[i]['private_heap']=data.hex()
            additions.append(dict(field=field,kind=ws[0]['projection_scope'],provider=ws[0]['provider'],status=ws[0]['status'],
                actual_values=[w['checkpoint_callback116'] for w in ws],canonical_original_provider=canonical,
                actual_create_entry_seq=[w['create_entry_seq'] for w in ws],
                independently_current_allocator_verified=True))
        raw_diffs=differences([cp['raw'] for cp in cps]); old_diffs=differences([cp['callback_identity_projection'] for cp in cps]); new_diffs=differences(projected)
        report['comparisons'].append(dict(scenario=key[0],phase=key[1],
            raw_strict_equal=not raw_diffs,existing_saved_projection_equal=not old_diffs,
            separate_observed_typed_identity_projection_equal=not new_diffs,
            raw_differences=raw_diffs,existing_projection_differences=old_diffs,
            separate_projection_remaining_differences=new_diffs,exact_added_field_certificates=additions,
            separate_projection_sha256=[sha(enc(p)) for p in projected],
            result_scope='typed identity comparison only; not a strict raw PASS and not global writer closure'))
    if oldbase is not None:
        baselines=[load(oldbase/f'implementation-{i}.json.gz') for i in range(3)]
        oldrows=[flatten(rows) for rows in baselines]
        order=[]
        for role in roles:
            for key,cp in role.cps.items():
                if key not in oldrows[role.number]:
                    order.append(dict(role=role.number,scenario=key[0],phase=key[1],baseline_checkpoint_missing=True))
                    continue
                old=oldrows[role.number][key]['raw'];cur=cp['raw']
                assert set(old)==set(cur)
                regions=[k for k in old if old[k]!=cur[k]]
                order.append(dict(role=role.number,scenario=key[0],phase=key[1],raw_equal_to_baseline=not regions,differing_regions=regions))
        report['optional_baseline_sequence_comparison']=dict(baseline=str(oldbase),observed_case_order=cases,
            baseline_case_order_by_role=[[r['scenario'] for r in rows] for rows in baselines],rows=order,
            interpretation='different preceding case orders can leave different stale bytes; a difference here alone is neither evidence of observer mutation nor a new product fault; this optional comparison does not alter core provenance or projection')
    assert before=={str(p):sha(p.read_bytes()) for p in files}
    report['read_only_input_hashes']=before
    report['script_sha256']=sha(Path(__file__).read_bytes())
    report['summary']=dict(roles=len(roles),cases=cases,checkpoints_per_role=len(roles[0].cps),
        sourceword_certificates=sum(len(row['source_words']) for x in report['roles'] for row in x['checkpoints']),
        all_source_identities_equal_across_roles=True,
        separate_typed_projection_equal_checkpoints=sum(x['separate_observed_typed_identity_projection_equal'] for x in report['comparisons']),
        remaining_OPEN_field_differences=sum(len(x['separate_projection_remaining_differences']) for x in report['comparisons']),
        strict_run_still_exit1_FAIL=True,global_last_writer_proved=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as stream:
        stream.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(output=str(output),sha256=sha(output.read_bytes()),summary=report['summary']),ensure_ascii=False))

if __name__=='__main__':
    main()
