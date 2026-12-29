"""Caller-owned launcher fixture adapters and exact backend PC mapping."""
from pathlib import Path
from contextlib import contextmanager
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import OracleGuest
NEW={'native_launcher_visibility': {'name': 'native_launcher_visibility', 'start': '0x203f846', 'end': '0x203f8b2', 'return': 'void'}, 'native_launcher_empty_hook': {'name': 'native_launcher_empty_hook', 'start': '0x203f8c2', 'end': '0x203f8c4', 'return': 'void'}, 'native_launcher_create_list': {'name': 'native_launcher_create_list', 'start': '0x203f8c4', 'end': '0x203f908', 'return': 'unsigned'}, 'native_launcher_select_category': {'name': 'native_launcher_select_category', 'start': '0x203f908', 'end': '0x203f9ae', 'return': 'void'}, 'native_launcher_populate_builtin': {'name': 'native_launcher_populate_builtin', 'start': '0x203f9b0', 'end': '0x203fa98', 'return': 'void'}, 'native_launcher_filter_builtin': {'name': 'native_launcher_filter_builtin', 'start': '0x203fa98', 'end': '0x203fb08', 'return': 'void'}, 'native_launcher_scan_downloaded': {'name': 'native_launcher_scan_downloaded', 'start': '0x203fb08', 'end': '0x203fed6', 'return': 'void'}, 'native_launcher_populate_downloaded': {'name': 'native_launcher_populate_downloaded', 'start': '0x203fed6', 'end': '0x2040002', 'return': 'void'}, 'native_launcher_draw_tabs': {'name': 'native_launcher_draw_tabs', 'start': '0x204006c', 'end': '0x2040102', 'return': 'void'}, 'native_home_proc': {'name': 'native_home_proc', 'start': '0x2040102', 'end': '0x20409e4', 'return': 'unsigned'}, 'native_launcher_main_create': {'name': 'native_launcher_main_create', 'start': '0x20409e4', 'end': '0x2040a48', 'return': 'void'}, 'native_launcher_select_entry': {'name': 'native_launcher_select_entry', 'start': '0x20425f2', 'end': '0x2042630', 'return': 'void'}, 'native_launcher_enqueue': {'name': 'native_launcher_enqueue', 'start': '0x20426f0', 'end': '0x20427a8', 'return': 'unsigned'}, 'native_launcher_grid_hit': {'name': 'native_launcher_grid_hit', 'start': '0x20427a8', 'end': '0x2042888', 'return': 'int'}}
SPEC={'imports': {'native_gui_backend_DrawBitmap': '0x2022c3c', 'native_gui_backend_BasicPutSubImage': '0x2022e50', 'native_fs_block_read': '0x2081e62', 'native_launcher_backend_access_mask': '0x204c998', 'native_launcher_backend_download_enabled': '0x2067f9a', 'native_launcher_backend_format': '0x20962b4', 'native_launcher_backend_MessageBox': '0x202a60a', 'native_launcher_backend_task_window': '0x2036b4a', 'native_launcher_backend_input_reset': '0x203e14e', 'native_launcher_backend_attach_window': '0x2068582', 'native_launcher_backend_refresh_resources': '0x2066f0c', 'native_launcher_backend_boot_warning': '0x20051ae', 'native_launcher_backend_return_condition': '0x20625cc', 'native_launcher_backend_shell_activate': '0x204357e', 'native_launcher_backend_return_home': '0x204313a', 'native_launcher_backend_window_image': '0x2038ff0', 'native_launcher_backend_trace': '0x205ea14', 'native_launcher_backend_audio': '0x200867c', 'native_launcher_backend_device_mode': '0x200507c', 'native_launcher_backend_load_program': '0x2042540'}}

FAMILY_FUNCTIONS=tuple(NEW)
VOID_CONTRACTS=tuple(n for n,f in NEW.items()if f['return']=='void')
SYSTEM_PIXELS=0x22929c4
ROS_COMPARED=0x2319e00

def boundary_address(lookup,index,name):
    """One exact known boundary; prefer the actual named ABI endpoint."""
    native=int(SPEC['imports'][name],16)
    if name=='native_launcher_backend_load_program':
        endpoint='native_launcher_compat_load_program' if index else 'native_launcher_run_file'
        if lookup[0].get('native_launcher_run_file')!=native or endpoint not in lookup[index] or name in lookup[index]:
            raise ValueError('missing launcher call adapter')
        return lookup[index][endpoint]
    direct={'native_launcher_backend_access_mask':'native_launcher_RefreshBuiltinAccess',
            'native_launcher_backend_download_enabled':'native_resource_HasPermission',
            'native_launcher_backend_device_mode':'native_resource_SetStandbyEnabled',
            'native_gui_backend_DrawBitmap':'native_gui_PutImageArea',
            'native_launcher_backend_MessageBox':'native_gui_MessageBox',
            'native_launcher_backend_input_reset':'native_gui_InitIme',
            'native_launcher_backend_attach_window':'native_launcher_ReloadFontAndPen',
            'native_launcher_backend_boot_warning':'native_boot_GetWarningFlag'}
    if name in direct:
        provider=direct[name]
        if lookup[0].get(provider)!=native or provider not in lookup[index] or name in lookup[index]:
            raise ValueError('missing or stale direct launcher provider: '+name)
        return lookup[index][provider]
    from basic_renderer_components import BASIC_DRAWING, basic_drawing_address
    if name in BASIC_DRAWING:
        provider,factory=BASIC_DRAWING[name]
        if native!=factory:raise ValueError('incorrect launcher drawing address')
        if provider in lookup[index] or name in lookup[index]:
            if provider in lookup[0] and provider not in lookup[index]:
                raise ValueError('missing launcher drawing provider')
            return basic_drawing_address(lookup[index],index,name)
    factory=[key for key,at in lookup[0].items()if at==native]
    if any(key not in lookup[index]for key in factory):
        raise ValueError('actual guest lacks a recovered boundary provider: '+name)
    matches={lookup[index][key]for key in factory}
    if name in lookup[index]:
        actual=lookup[index][name]
        if index and actual==native and any(at!=native for at in matches):
            raise ValueError('stale native boundary alias bypasses C: '+name)
        return actual
    if len(matches)>1:raise ValueError('conflicting actual launcher boundary aliases: '+name)
    return next(iter(matches))if matches else native

class ReservedRemote:
    def __init__(self,remote):self.remote=remote;self.owned=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,command):
        result=self.remote.command(command)
        if result=='OK'and command.startswith(('Z0,','z0,')):
            pc=int(command.split(',')[1],16)
            assert pc!=STOP,'caller STOP is not a launcher-owned boundary'
            if command.startswith('Z0,'):self.owned.add(pc)
            else:self.owned.discard(pc)
        return result
    def close(self):
        for pc in tuple(self.owned):
            assert self.remote.command(f'z0,{pc:x},2')=='OK';self.owned.remove(pc)

class LauncherGuestAdapter(OracleGuest):
    """Local run view; no guest/transport/class/global monkey-patching."""
    def __init__(self,guest,lookup):
        self.remote=ReservedRemote(guest.remote)
        self.void_entries=set(getattr(guest,'void_entries',set()))|{lookup[n]for n in VOID_CONTRACTS}
        self.desktop_entry=getattr(guest,'desktop_entry',lookup.get('native_gui_desktop_proc',0x2036518))
    def close(self):self.remote.close()

@contextmanager
def fixture_adapters(guests,lookup):
    assert len(guests)==len(lookup)==3
    for table in lookup:assert set(FAMILY_FUNCTIONS)<=table.keys(),'complete launcher14 providers required'
    for n,f in NEW.items():assert lookup[0][n]==int(f['start'],16),'factory entry differs: '+n
    adapters=[];saved=[]
    try:
        for guest,table in zip(guests,lookup):
            # The original isolated process began with these zero RAM inputs.
            # Make them explicit in a reused full-suite guest, then restore.
            saved.append((guest,guest.remote.read(SYSTEM_PIXELS,68),guest.remote.read(ROS_COMPARED,0xdc)))
            guest.remote.write(SYSTEM_PIXELS,bytes(68));guest.remote.write(ROS_COMPARED,bytes(0xdc))
            adapters.append(LauncherGuestAdapter(guest,table))
        yield adapters
    finally:
        for adapter in adapters:adapter.close()
        for guest,pixels,ros in saved:
            guest.remote.write(SYSTEM_PIXELS,pixels);guest.remote.write(ROS_COMPARED,ros)

@contextmanager
def isolated_phase_input(adapters):
    """The old per-phase process had an initially zero list handle.

    Only this proven launcher global outside GA/K is supplied. HomeCreate
    may change it during a phase. Restore the caller word even on failure.
    """
    saved=[]
    try:
        for guest in adapters:
            saved.append((guest.remote,guest.remote.read(0x22a42a4,4)))
            guest.remote.write(0x22a42a4,bytes(4))
        yield
    finally:
        for remote,raw in saved:remote.write(0x22a42a4,raw)

def original_records(phase,records,excluded_labels=()):
    path=Path(__file__).resolve().parents[1]/'tests/fixtures/launcher-home-native-records.json.gz'
    with gzip.open(path,'rt',encoding='utf-8')as stream:expected=json.load(stream)[phase]
    omitted=[]
    if excluded_labels:
        allowed={f'kind-{kind}-enabled-256'for kind in range(11)}
        assert phase=='scan-final'and set(excluded_labels)==allowed and len(excluded_labels)==11
        omitted=[row for row in expected if row['label']in allowed]
        assert len(omitted)==11 and len(expected)==105
        expected=[row for row in expected if row['label']not in allowed]
    if records!=expected:raise AssertionError('launcher native records/order/digests differ: '+phase)
    return omitted

class TypedAppEntryIdentity:
    """Allow exactly record13.entry, never arbitrary pointer-valued words.

    Linked ROM is a read-only product assertion. A moved guest starting from
    the factory kernel receives just this proven slot as its actual moved C
    callback input; the original word is restored on exit. No old pointer is
    written into the linked candidate and no record data is otherwise changed.
    """
    TABLE=0x21e75e0
    RECORD=0x21e8758
    SLOT=0x21e875c
    FACTORY=0x205fae6
    FILTER=0x22a4368
    SELECTED=0x22a6c30
    PROVIDER='native_settings_RunMain'
    INDEX=13
    def __init__(self,guests,lookup,out,registry_index=13):
        if registry_index==15:
            self.INDEX=15;self.RECORD=0x21e8a08;self.SLOT=0x21e8a0c
            self.FACTORY=0x206e018;self.PROVIDER='native_resource_manager'
        elif registry_index==16:
            self.INDEX=16;self.RECORD=0x21e8b60;self.SLOT=0x21e8b64
            self.FACTORY=0x206b0fa;self.PROVIDER='native_time_settings'
        elif registry_index!=13:raise ValueError('only exact independently proved AppEntry13/15/16 identities are supported')
        self.guests=guests;self.lookup=lookup;self.out=Path(out);self.owned=[];self.records=[];self.lineage=[];self.completed=False
        raw=config.SOURCE.read_bytes()
        assert hashlib.sha256(raw).hexdigest()=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
        start=64+self.RECORD-0x2000000;self.factory=raw[start:start+344]
        assert struct.unpack_from('<I',self.factory,4)[0]==self.FACTORY
        self.recovered=self.PROVIDER in lookup[0]
        if self.recovered:assert lookup[0][self.PROVIDER]==self.FACTORY
        elif any(self.PROVIDER in m for m in lookup[1:]):raise ValueError('incomplete RunMain lookup contract')
        self.expected=[]
    def prepare(self):
        for i,g in enumerate(self.guests):
            target=self.lookup[i][self.PROVIDER]if self.recovered else self.FACTORY
            if self.recovered and i:
                assert(0x2396000<=target<0x2400000)or(0x2700000<=target<0x27e0000),'RunMain must be an actual C provider'
            expected=self.factory[:4]+struct.pack('<I',target)+self.factory[8:]
            actual=g.remote.read(self.RECORD,344)
            if i==2 and self.recovered and actual==self.factory and target!=self.FACTORY:
                self.owned.append((g,actual))
                g.remote.write(self.SLOT,struct.pack('<I',target))
                actual=g.remote.read(self.RECORD,344)
            assert actual==expected,('actual AppEntry13 ROM fields/target differ',i,target)
            self.expected.append(expected)
    def canonicalize_filter_copy(self,remote,index,name,returns,raw,arena_start,label):
        if name!='native_launcher_filter_builtin':return raw
        mask=returns.get('access_mask',0)&0xffffffff
        if not(mask&(1<<self.INDEX)):return raw
        rank=(mask&((1<<self.INDEX)-1)).bit_count();destination=self.FILTER+rank*344
        expected=self.expected[index]
        assert remote.read(self.RECORD,344)==expected,'source AppEntry13 changed'
        actual=remote.read(destination,344)
        assert actual==expected,'filter result must copy the complete actual AppEntry13'
        offset=destination-arena_start
        assert offset>=0 and offset+344<=len(raw[0])
        assert raw[0][offset:offset+344]==actual
        target=struct.unpack_from('<I',actual,4)[0]
        result=list(raw);block=bytearray(result[0]);block[offset+4:offset+8]=struct.pack('<I',self.FACTORY);result[0]=bytes(block)
        self.records.append({'function':name,'label':label,'guest':index,'source_ROM_record':hex(self.RECORD),
            'source_typed_slot':hex(self.SLOT),'mask':hex(mask),'selected_record_rank':rank,'destination_record':hex(destination),
            'exact_field':hex(destination+4),'actual_target':hex(target),'canonical_factory_identity':hex(self.FACTORY),
            'changed_comparison_bytes':4 if target!=self.FACTORY else 0,'whole344_copy_strict_before_field_mapping':True,
            'raw_source_record_hex':expected.hex(),'raw_destination_record_hex':actual.hex()})
        return result
    def verify_lineage(self,adapters):
        """Two auxiliary real calls/guest; not added to the1321 case total."""
        for i,g in enumerate(adapters):
            r=g.remote;ga=r.read(0x22a4300,0x2d00);kernel=r.read(0x2380600,0x400)
            try:
                r.write(0x22a4300,bytes(0x2d00));r.write(0x2380600,bytes(0x400))
                def mask(remote,v):return 1<<self.INDEX,{'kind':'typed-copy-mask'+str(self.INDEX)}
                def old(remote,v):raise AssertionError(('old launcher copy body',hex(v[16])))
                handlers={boundary_address(self.lookup,i,'native_launcher_backend_access_mask'):mask}
                if i:handlers.update({int(f['start'],16):old for f in NEW.values()})
                g.run(self.lookup[i]['native_launcher_filter_builtin'],[],handlers=handlers)
                assert struct.unpack('<I',r.read(0x23808c0,4))[0]==self.FILTER
                filtered=r.read(self.FILTER,344);assert filtered==self.expected[i]
                g.run(self.lookup[i]['native_launcher_select_entry'],[5<<16,0],handlers=({int(f['start'],16):old for f in NEW.values()}if i else{}))
                selected=r.read(self.SELECTED,344);assert selected==filtered==self.expected[i]
                self.lineage.append({'guest':i,'source_ROM_record':hex(self.RECORD),'typed_ROM_slot':hex(self.SLOT),
                    'filter_mask':hex(1<<self.INDEX),'real_pointer_table_field':'0x23808c0','filtered_record':hex(self.FILTER),
                    'selected_record':hex(self.SELECTED),'selected_entry_field':'0x22a6c34',
                    'actual_target':hex(struct.unpack_from('<I',selected,4)[0]),'whole344_bytes_exact_at_both_real_copy_stages':True,
                    'raw_ROM_hex':self.expected[i].hex(),'raw_filtered_hex':filtered.hex(),'raw_selected_hex':selected.hex()})
            finally:r.write(0x22a4300,ga);r.write(0x2380600,kernel)
    def close(self):
        for guest,original in reversed(self.owned):
            guest.remote.write(self.SLOT,original[4:8]);assert guest.remote.read(self.RECORD,344)==original
        report={'result':'PASS'if self.completed else'INCOMPLETE_AFTER_EXCEPTION','scope':f'Exactly AppEntry{self.INDEX}.entry+4. Linked product ROM never patched. Moved typed input restored.',
            'C_RunMain_present':self.recovered,'ordinary_copy_checks':self.records,'auxiliary_real_copy_lineage':self.lineage,
            'auxiliary_subject_calls_per_guest':2,'moved_ROM_slot_inputs_relocated':len(self.owned),'moved_slot_restored':True,
            'no_generic_value_or_RAM_pointer_normalization':True,'other340_record_bytes_strict':True}
        self.out.mkdir(parents=True,exist_ok=True)
        (self.out/f'typed-AppEntry{self.INDEX}-copy-identity.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

class TypedBuiltinAppIdentities:
    """Two exact PFUN fields; no normalization of arbitrary equal-valued words."""
    def __init__(self,guests,lookup,out):
        present=['native_time_settings'in row for row in lookup]
        if any(present)and not all(present):raise ValueError('partial Time16 identity namespace')
        indices=(13,15,16)if all(present)else(13,15)
        self.identities=[TypedAppEntryIdentity(guests,lookup,out,registry_index=n)for n in indices]
    def prepare(self):
        for identity in self.identities:identity.prepare()
    def canonicalize_filter_copy(self,*args):
        current=list(args)
        for identity in self.identities:
            current[4]=identity.canonicalize_filter_copy(*current)
        return current[4]
    def verify_lineage(self,adapters):
        for identity in self.identities:identity.verify_lineage(adapters)
    @property
    def completed(self):return all(identity.completed for identity in self.identities)
    @completed.setter
    def completed(self,value):
        for identity in self.identities:identity.completed=value
    def close(self):
        for identity in reversed(self.identities):identity.close()
