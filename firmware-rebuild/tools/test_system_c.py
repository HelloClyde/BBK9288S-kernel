"""Whole-recovery batch oracle: C implementations and native call contracts.

Uses three private stopped QEMU guests, native machine code as the oracle.
Synthetic window/DC objects; SendMessage is trapped only to compare wrapper
arguments and controlled returns. Real message dispatch is tested separately
on the full GUI. No NAND or physical device is opened by this tool.
"""
import source_tree
from pathlib import Path
import argparse,collections,gzip,hashlib,importlib,json,random,struct,subprocess,sys
from test_c_recovery import Guest,STACK,STOP,ROOT,config
from link_c_module import build as link_C
from c33_assembly import sha
from typed_fs_physical import all_C_data_sources
from oracle_provider_aliases import expand_provider_aliases,selected_C_provider_symbols
OBJ=0x27d0000;OUT=OBJ+0x400;FONT=OBJ+0x600;RET=0x27ff020

def validate_candidate(kernel,spec,inputs):
    """Reject stale images before a guest can accidentally test legacy code."""
    metadata=json.loads(kernel.with_suffix('.json').read_text())
    if metadata.get('output_sha256')!=inputs['kernel']:raise ValueError('candidate metadata does not match image')
    for function in spec['functions']:
        at=int(metadata.get('symbols',{}).get(function['name'],'0'),16)
        import iram_idle as idle
        import iram_power as power
        import prefix_hardware as early
        if function['name']in early.REGIONS:
            early.require(early.active(spec)and at==early.REGIONS[function['name']][0],'wrong fixed ROM entry')
            raw,_=early.inspect(kernel.parent/'system-C.elf')
            early.require(kernel.read_bytes()[64+early.FIRST-early.BASE:64+early.LAST-early.BASE]==raw,'fixed ROM bytes')
            continue
        if function['name']in power.wake.REGIONS:
            if not power.active(spec) or at!=power.wake.REGIONS[function['name']][0]:raise ValueError('wrong wake entry')
            raw,_=power.wake.inspect(kernel.parent/'system-C.elf')
            a,z,*_=power.wake.REGIONS[function['name']]
            off=a+power.wake.OFFSET-0x2000000+64
            if kernel.read_bytes()[off:off+z-a]!=raw[a-power.wake.FIRST:z-power.wake.FIRST]:raise ValueError('wake image mismatch')
            continue
        if function['name']==power.NAME:
            if not power.active(spec) or at!=power.VMA:raise ValueError('invalid staged power address')
            raw,_=power.inspect(kernel.parent/'system-C.elf')
            if kernel.read_bytes()[64+0xfd8:64+0xfd8+power.SIZE]!=raw:raise ValueError('power copy differs from ELF')
            continue
        import iram_speech as speech
        if function['name']in speech.REGIONS:
            if not speech.active(spec) or at!=speech.REGIONS[function['name']][0]:raise ValueError('invalid speech address')
            raw,_=speech.inspect(kernel.parent/'system-C.elf')
            data=kernel.read_bytes()[64:]
            if not all(raw[p-speech.FIRST:q-speech.FIRST]==data[speech.OFFSET+p-0x2000000:speech.OFFSET+q-0x2000000]for p,q in speech.RANGES):
                raise ValueError('speech copy differs from ELF')
            continue
        if function['name']==idle.NAME:
            if not idle.active(spec) or at!=idle.VMA:raise ValueError('invalid fixed IRAM address')
            raw,_=idle.inspect(kernel.parent/'system-C.elf')
            rotation,_=idle.rotation.inspect(kernel.parent/'system-C.elf')
            if kernel.read_bytes()[64+0x1bfc:64+0x1cd6]!=rotation:raise ValueError('rotation copy differs from ELF')
            if kernel.read_bytes()[64+0x1b9c:64+0x1bfc]!=raw:raise ValueError('boot copy differs from ELF')
            continue
        if not 0x2396000<=at<0x2400000:
            from low_provider import check
            check(kernel,kernel.read_bytes()[64:],function['name'],at)
    for support in spec.get('cpu_support',[]):
        if not 0x2396000<=int(metadata.get('symbols',{}).get(support['name'],'0'),16)<0x2400000:
            raise ValueError('candidate lacks audited CPU support: '+support['name'])
    receipt_path=kernel.parent/'system-C-build-validation.json'
    if receipt_path.exists():
        r=json.loads(receipt_path.read_text())
        if (r.get('output_sha256')!=inputs['kernel'] or r.get('C_profile_sha256')!=inputs['profile'] or
                r.get('C_sources_sha256')!=inputs['sources'] or r.get('C_headers_sha256')!=inputs['headers'] or
                r.get('C_data_sources_sha256',{})!=inputs.get('data_sources',{})):
            raise ValueError('candidate build receipt/profile/source inputs are stale')
    return metadata


def require_complete_coverage(counts,records,spec,inputs,out):
    """Keep completed observations even when subject accounting is incomplete."""
    expected={f['name']for f in spec['functions']}
    positive={name for name,count in counts.items()if count>0}
    missing=sorted(expected-positive);unexpected=sorted(set(counts)-expected)
    if not missing and not unexpected:return
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    records_path=out/'incomplete-subject-coverage-cases.json.gz'
    with gzip.open(records_path,'wt',encoding='utf-8')as stream:json.dump(records,stream)
    report={'result':'FAIL_INCOMPLETE_SUBJECT_COVERAGE','full_validation_passed':False,
        'input_hashes':inputs,'missing_positive_subjects':missing,'unexpected_subjects':unexpected,
        'per_function':dict(counts),'accumulated_case_records':len(records),
        'counted_subject_calls':sum(counts.values()),'records':str(records_path),
        'record_scope':'Accumulated GUI/ROS/runtime records; core records remain in the separate core report.'}
    (out/'incomplete-subject-coverage-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    raise AssertionError('C subject coverage incomplete; missing='+repr(missing)+' unexpected='+repr(unexpected)+'; see incomplete-subject-coverage-validation.json')

class OracleGuest(Guest):
    def run(self,address,args,wrapper=None,reply=0,trap_at=0x2038024,handlers=None,psr=None):
        r=self.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)]
        register_args=list(args[:4]);v[6:10]=register_args+[0]*(4-len(register_args))
        v[15]=0;v[16]=address;v[17]=0;v[18]=STACK
        if psr is not None:v[17]=psr
        extra=args[4:]
        r.write(STACK,struct.pack('<I',STOP)+(struct.pack('<'+'I'*len(extra),*extra)if extra else b''))
        r.write(RET,bytes.fromhex('4006'));r.setregs(v)
        calls=[]
        stops=set(handlers or {})
        if wrapper:stops.add(trap_at)
        # Broadcast and SendMessage share a translation unit. C may inline
        # its zero-window SendMessage into a direct desktop-proc call. That
        # receiver has the same four observable args/return contract.
        desktop_entry=getattr(self,'desktop_entry',0x2036518)
        if wrapper=='BroadcastMessage':stops.add(desktop_entry)
        for pc in stops:assert r.command(f'Z0,{pc:x},2')=='OK'
        while True:
            response=r.command('c');assert response.startswith(('T05','S05')),response
            after=r.regs()
            if after[16]==STOP:break
            if after[16]in(handlers or{}):
                value,event=handlers[after[16]](r,after);calls.append(event)
                after[4]=value&0xffffffff;after[16]=RET;r.setregs(after);continue
            assert wrapper and(after[16]==trap_at or(wrapper=='BroadcastMessage'and after[16]==desktop_entry)),list(map(hex,after))
            record=list(after[6:10])
            if wrapper in ('SetTimer','KillTimer'):
                count=3 if wrapper=='SetTimer'else 2
                record[3]=list(struct.unpack('<'+'I'*count,r.read(after[9],4*count)))
            elif wrapper=='BroadcastMessage':
                record[3]=list(struct.unpack('<3I',r.read(after[9]+4,12)))
            calls.append(record);after[4]=reply;after[16]=RET;r.setregs(after)
        for pc in stops:assert r.command(f'z0,{pc:x},2')=='OK'
        assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,'C33 callee-save/SP mismatch'
        if psr is not None:assert after[17]==psr,('PSR not restored',hex(address),hex(after[17]),hex(psr))
        self.last_regs=after
        # SDK void APIs specify side effects, not incidental R4 spills.
        value=None if address in getattr(self,'void_entries',set())else after[4]
        return value,calls

def additional_GUI_batches(guests,lookup,out,spec,only=None,preflight_only=False):
    """Run complete stateful GUI families; retain records versus call counts."""
    registry=[
        ('GUI_classes',{'gui_window_classes.c'},'test_gui_window_classes'),
        ('GUI_captions',{'gui_caption_pool.c'},'test_gui_caption_pool'),
        ('GUI_GC_lifecycle',{'gui_gc_lifecycle.c','gui_gc_palette.c'},'test_gui_gc_lifecycle'),
        ('GUI_constructed_rendering',{'gui_gc_lifecycle.c','gui_gc_palette.c','gui_frames.c','gui_gdi_outlines.c','gui_font_registry.c'},'test_gui_constructed_rendering'),
        ('GUI_regions',{'gui_rectangles.c','gui_clip_regions.c'},'test_gui_clip_regions'),
        ('GUI_DC',{'gui_dc_lifecycle.c'},'test_gui_dc_lifecycle'),
        ('GUI_default_core',{'gui_window_default_core.c'},'test_gui_window_default_core'),
        ('GUI_geometry',{'gui_window_geometry.c'},'test_gui_window_geometry_menu'),
        ('GUI_input',{'gui_window_input_scroll.c'},'test_gui_window_input_scroll'),
        ('GUI_paint_text',{'gui_window_paint_text.c'},'test_gui_window_paint_text'),
        ('GUI_invalidation',{'gui_paint_invalidation.c','gui_dc_clip_selection.c'},'test_gui_paint_invalidation'),
        ('GUI_visible',{'gui_visible_regions.c'},'test_gui_visible_regions'),
        ('GUI_desktop_manager',{'desktop_support.c','desktop_scroll.c','desktop_timers.c','desktop_filters.c',
            'desktop_proc.c','desktop_manager_dispatch.c','desktop_lifecycle.c','desktop_mouse.c','desktop_move.c',
            'desktop_menu.c','desktop_damage.c'},'test_gui_desktop_manager'),
        ('GUI_basic_controls',{'basic_registration.c','basic_state_support.c','button_content.c','button_frames.c',
            'button_geometry.c','button_invert.c','button_proc.c','button_radio.c','static_control.c'},'test_gui_basic_controls'),
        ('GUI_pixels',{'gui_raster_pixel.c','gui_gal_color.c','gui_gdi_pixel.c'},'test_gui_pixels'),
        ('GUI_packed_rows',{'gui_packed_rows.c'},'test_gui_packed_rows'),
        ('GUI_GAL_drawing',{'gui_gal_drawing.c','gui_gc_clipping.c','gui_gc_lines.c'},'test_gui_gal_drawing'),
        ('GUI_ListBox', {'listbox_items.c', 'listbox_registration.c', 'listbox_search.c', 'listbox_proc.c', 'listbox_geometry.c', 'listbox_paint.c', 'listbox_scroll.c'}, 'test_gui_listbox'),
        ('GUI_Combo_Edit',{'combo_edit_paint.c','combo_edit_registration.c','combobox_messages.c','combobox_proc.c','edit_proc.c','edit_viewport.c'},'test_gui_combo_edit'),
        ('GUI_scroll_services',{'window_scroll_services.c'},'test_gui_scroll_services'),
        ('GUI_move_bitblt',{'gui_bitblt_pixels.c','gui_bitblt_gal.c','gui_bitblt_window.c'},'test_gui_move_bitblt'),
        ('GUI_FillBox',{'gui_fillbox.c'},'test_gui_fillbox'),
        ('GUI_HW_CopyBytes',{'gui_hw_copy.c'},'test_gui_hw_copy'),
        ('GUI_Bitmap8',{'gui_bitmap_fill.c','gui_bitmap_gal.c'},'test_gui_bitmap')]
    functions={f['name']:f for f in spec['functions']};sources={Path(f['source']).name for f in spec['functions']};batches={};prepared=[]
    for label,required_sources,module_name in registry:
        if not sources&required_sources:continue
        if not required_sources<=sources:raise ValueError('partially integrated GUI family: '+label)
        if label=='GUI_geometry'and'native_soft_double_add'in functions:
            from test_runtime_soft_float import FAMILY_FUNCTIONS as soft_names
            if not set(soft_names)<=functions.keys():raise ValueError('partial soft closure cannot supply GUI geometry')
            module_name='test_runtime_soft_geometry'
        module=importlib.import_module(module_name);names=set(module.FAMILY_FUNCTIONS)
        if not names<=functions.keys():raise ValueError('missing GUI family C entries: '+label)
        if not set(getattr(module,'REQUIRED_C_PROVIDERS',()))<=functions.keys():raise ValueError('missing GUI family C dependency providers: '+label)
        if only and not names&only:continue
        for name in module.VOID_CONTRACTS:
            if name in functions and functions[name].get('return')!='void':
                raise ValueError('GUI void contract disagrees with profile: '+name)
        for entry in ('exercise',*module.EXTRA_EXERCISES):
            if not callable(getattr(module,entry,None))or entry not in module.EXPECTED_COUNTS:
                raise ValueError('missing GUI exercise/count contract: '+label+':'+entry)
        prepared.append((label,module_name,module,names))
    if preflight_only:
        return {label:{'module':module_name,'subjects':sorted(names),'void_contracts':list(module.VOID_CONTRACTS)}
            for label,module_name,module,names in prepared}
    for label,module_name,module,names in prepared:
        counts=collections.Counter();records=[];differences=[];domain_observations=[];exercises={}
        folder=out/module_name;folder.mkdir(parents=True,exist_ok=True)
        for entry in ('exercise',*module.EXTRA_EXERCISES):
            destination=folder/entry;destination.mkdir(exist_ok=True)
            result=getattr(module,entry)(guests,lookup,destination)
            expected=module.EXPECTED_COUNTS[entry];cases=result['cases']
            assert result['case_count']==len(cases)==expected['cases'],(label,entry,'record count')
            assert result['function_calls']==sum(result['per_function'].values())==expected['function_calls'],(label,entry,'call count')
            intentional=result.get('intentional_differences',[])
            assert len(intentional)==expected.get('intentional_differences',0),(label,entry,'intentional differences')
            observed=result.get('input_domain_corrections',[])
            assert len(observed)==expected.get('input_domain_observations',expected.get('input_domain_corrections',0)),(label,entry,'input domain observations')
            assert result.get('input_domain_observation_count',len(observed))==len(observed)
            assert result.get('result')in(None,'PASS','NARROW_EQUALITY_PASSED_WITH_INTENTIONAL_DIFFERENCES'),(label,entry,result.get('result'))
            counts.update(result['per_function']);records.extend({**row,'GUI_family':label,'exercise':entry}for row in cases)
            differences.extend(intentional)
            domain_observations.extend(observed)
            with gzip.open(destination/'cases.json.gz','wt',encoding='utf-8')as stream:json.dump(cases,stream)
            detail={k:v for k,v in result.items()if k not in('cases','per_function')}
            (destination/'exercise-validation.json').write_text(json.dumps(detail,indent=2)+'\n',encoding='utf-8')
            exercises[entry]={k:v for k,v in detail.items()if k!='intentional_differences'}
            print(f'{label} {entry}: {len(cases)} records / {result["function_calls"]} logical calls passed',flush=True)
        assert set(counts)<=functions.keys(),(label,'unknown subject entry')
        required_subjects=set(getattr(module,'REQUIRED_SUBJECT_COVERAGE',()))
        assert required_subjects<=names,(label,'required subject outside the declared GUI family')
        missing=sorted(required_subjects-{name for name,count in counts.items()if count>0})
        if missing:
            failure={'result':'FAIL_INCOMPLETE_GUI_FAMILY_SUBJECT_COVERAGE','family':label,
                'missing_positive_subjects':missing,'per_function':dict(counts),'case_records':len(records),
                'full_validation_passed':False}
            (folder/'incomplete-subject-coverage-validation.json').write_text(json.dumps(failure,indent=2)+'\n',encoding='utf-8')
            raise AssertionError(label+' lacks direct subject coverage: '+repr(missing))
        batches[label]={'per_function':dict(counts),'cases':records,'case_count':len(records),
            'function_calls':sum(counts.values()),'intentional_differences':differences,
            'input_domain_observations':domain_observations,
            'scope':{'exercises':exercises,'selection_runs_complete_stateful_family':True,
                'intentional_differences_are_not_counted_as_equal_cases':True,
                'fixtures_and_undefined_input_limits':module.__doc__,'physical_device':False,'NAND_opened':False}}
    return batches

def additional_ROS_batches(guests,lookup,out,spec,only=None):
    """Integrate independent service-family oracles without repeating suites.

    Stateful pool sequences run as a family, including prerequisite helper
    calls. Standalone tools may persist their records rather than return a
    list; retain their raw PSR observations and explicit fixture contracts.
    """
    registry=[('ROS_flags_mailboxes','ros_flags_mailboxes.c','test_ros_flags_mailboxes'),
        ('ROS_timer_services','ros_timer_services.c','test_ros_timer_services'),
        ('ROS_init_cpu','ros_init_cpu.c','test_ros_init_cpu'),
        ('ROS_memory_pools','ros_memory_pools.c','test_ros_memory_pools'),
        ('ROS_message_buffers','ros_message_buffers.c','test_ros_message_buffers'),
        ('ROS_misc_services','ros_misc_services.c','test_ros_misc_services')]
    batches={}
    for label,source,module in registry:
        names={f['name']for f in spec['functions']if f['source']==source}
        if not names or (only and not names&only):continue
        folder=out/module;folder.mkdir(parents=True,exist_ok=True)
        selection=None if source=='ros_memory_pools.c'else only
        value=importlib.import_module(module).exercise(guests,lookup,folder,only=selection)
        cases=value['cases']
        if isinstance(cases,int):
            filename=value.get('records','cases.json.gz')
            with gzip.open(folder/filename,'rt',encoding='utf-8')as stream:cases=json.load(stream)
            assert len(cases)==value['cases']
        records=[]
        for row in cases:
            row=dict(row)
            row.setdefault('label',row['function']+' '+json.dumps(row.get('input',row.get('args',[])),sort_keys=True))
            row.setdefault('digest',row.get('result_sha256',hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()))
            records.append(row)
        assert len(records)==sum(value['per_function'].values())
        scope=value.get('scope',{})
        if isinstance(scope,str):scope={'description':scope}
        scope.update({k:v for k,v in value.items()if k not in ('scope','cases','per_function','result')})
        if source=='ros_memory_pools.c':scope['stateful_family_includes_prerequisite_helpers']=True
        if source=='ros_init_cpu.c':scope['unified_scheduler_targets']='per implementation; linked/moved guests execute C scheduler'
        batches[label]={'per_function':value['per_function'],'cases':records,'scope':scope}
    return batches

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/system-c-validation')
    p.add_argument('--dispatch-only',action='store_true',help='debug dispatch batch only; never writes the full-system acceptance receipt')
    p.add_argument('--gui-families-only',action='store_true',help='new GUI service-family fixtures only; never full-system acceptance')
    p.add_argument('--runtime-families-only',action='store_true',help='complete arithmetic/FS path families only; never full-system acceptance')
    p.add_argument('--only-function',action='append',help='limit --dispatch-only to named recovered functions')
    p.add_argument('--capture-timeouts',action='store_true',help='Failure-only read-only Ctrl-C/protocol/CPU diagnostic; preserves ordinary command timeout and guards')
    a=p.parse_args()
    if sum([a.dispatch_only,a.gui_families_only,a.runtime_families_only])>1:p.error('choose one partial validation mode')
    if a.only_function and not(a.dispatch_only or a.gui_families_only or a.runtime_families_only):p.error('--only-function requires a partial validation mode')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text())
    # Validate every selected fixture contract before any guest executes.
    from test_runtime_families import exercise_families
    exercise_families(None,None,None,spec,only=set(a.only_function or[]),preflight_only=True)
    additional_GUI_batches(None,None,None,spec,only=set(a.only_function or[]),preflight_only=True)
    def inputs():
        return {'kernel':sha(a.kernel),'profile':sha(profile),
            'sources':{n:sha(source_tree.sources(ROOT/'firmware-rebuild/src').file(n))for n in sorted({f['source']for f in spec['functions']})},
            'headers':{p.name:sha(p)for p in sorted((ROOT/'firmware-rebuild/src').rglob('*.h'))},
            'data_sources':{n:sha(source_tree.sources(ROOT/'firmware-rebuild/src').file(n))for n in all_C_data_sources(spec)}}
    initial_inputs=inputs()
    new=validate_candidate(a.kernel,spec,initial_inputs)['symbols']
    # Re-run the established four-function suite against this exact image.
    if not(a.dispatch_only or a.gui_families_only or a.runtime_families_only):
        subprocess.run([sys.executable,str(ROOT/'firmware-rebuild/tools/test_c_recovery.py'),'--kernel',str(a.kernel),'--out',str(out/'core')],check=True)
        core=json.loads((out/'core/C-differential-validation.json').read_text())
    else:core={'per_function':{}}
    needs_app_range=any(Path(f['source']).name=='launcher_program_loader.c'for f in spec['functions'])
    main_C=json.loads((a.kernel.parent/'C/C-probe.json').read_text(encoding='utf8'))
    from oracle_module_placement import choose_moved_module_address,validate_moved_module_extents
    from oracle_module_ownership import choose_isolated_moved_address,static_plan,IsolatedModuleGuests
    moved_address=choose_isolated_moved_address(main_C)if needs_app_range else choose_moved_module_address(main_C,needs_application_range=False)
    moved=link_C(out/'moved',address=moved_address,profile=profile,image_link=needs_app_range)
    if needs_app_range:
        placement=static_plan(main_C,moved)
        (out/'moved-code-placement-budget.json').write_text(json.dumps(placement,indent=2)+'\n',encoding='utf8')
    from oracle_provider_aliases import original_provider_symbols
    lookup=[original_provider_symbols(spec),
        selected_C_provider_symbols(spec,new),selected_C_provider_symbols(spec,{**moved['symbols'],**moved.get('CPU_labels',{}),**moved.get('C_support',{})})]
    lookup=[expand_provider_aliases(spec,values)for values in lookup]
    ownership=None
    guests=[];timeout_handles=[];rng=random.Random(928833);records=[];counts=collections.Counter(core['per_function'])
    try:
        guest_options={}
        if any(Path(f['source']).name=='fs_attributes.c'for f in spec['functions']):
            from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
            guest_options['qemu_args']=REQUIRED_GUEST_QEMU_ARGS
        if any(Path(f['source']).name=='usb_cpu_boundaries.c'for f in spec['functions']):
            guest_options['qemu_args']=(*guest_options.get('qemu_args',()),'-cpu','c33l05,exit-on-halt=off')
        for image,name in ((config.SOURCE,'original'),(a.kernel,'linked-C'),(config.SOURCE,'moved-C')):
            guests.append(OracleGuest(image,out,name,**guest_options))
        for index,g in enumerate(guests):
            g.void_entries={lookup[index][f['name']]for f in spec['functions']if f.get('return')=='void'}
            g.desktop_entry=lookup[index].get('native_gui_desktop_proc',0x2036518)
            if a.capture_timeouts:
                from timeout_observer import install
                timeout_handles.append(install(g,out/'failure-states',('original','linked-C','moved-C')[index],implementation=index,
                    context=lambda:{'driver':'test_system_c','selected_functions':a.only_function or[],'profile_sha256':initial_inputs['profile']}))
        if needs_app_range:
            ownership=IsolatedModuleGuests(guests,[config.SOURCE,a.kernel,config.SOURCE],
                [None,main_C,moved],lookup,spec,initial_inputs['profile'],
                [None,a.kernel.parent/'C/C-probe.bin',out/'moved/C-probe.bin'],config.QEMU)
            (out/'pre-module-ownership.json').write_text(json.dumps(ownership.verify(lookup),indent=2)+'\n',encoding='utf8')
        else:
            guests[2].remote.write(int(moved['address'],16),(out/'moved/C-probe.bin').read_bytes())
        for index,g in enumerate(guests):
            module=(None,main_C,moved)[index]
            g.launcher_flow_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.listbox_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.combo_edit_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.scroll_services_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.text_rendering_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.frames_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.gc_lifecycle_inputs={'profile':spec,'module':module,'existing_breakpoints':{STOP}}
            g.draw_text_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.font_lifecycle_inputs={'profile':spec,'module':module,'breakpoints':{STOP}}
            g.bitmap_inputs={'profile':spec,'module':module}
            g.move_bitblt_inputs={'profile':spec,'module':module}
            g.hardware_copy_inputs={'profile':spec,'module':module}
            g.fillbox_inputs={'profile':spec,'module':module}
            g.hw_copy_inputs={'existing_breakpoints':frozenset({STOP})}
        # Run strict raw-register arithmetic on freshly stopped guests, before
        # historical IRQ/scheduler fixtures can leave unrelated pending state.
        more_runtime={}
        if not(a.dispatch_only or a.gui_families_only):
            from test_runtime_families import exercise_families
            from runtime_family_guest_scope import DedicatedFamilyGuests
            def hardware_observer(g,folder,index,label):
                from timeout_observer import install
                return install(g,folder/'failure-states',('original','linked-C','moved-C')[index],implementation=index,
                    context=lambda:{'driver':'test_system_c','family':label,'profile_sha256':initial_inputs['profile']})
            dedicated=DedicatedFamilyGuests(OracleGuest,config.SOURCE,a.kernel,guest_options,spec,lookup,moved,
                out/'moved/C-probe.bin',out/'dedicated-runtime',observer=hardware_observer if a.capture_timeouts else None,
                primary=main_C,primary_binary=a.kernel.parent/'C/C-probe.bin')
            more_runtime=exercise_families(guests,lookup,out,spec,only=set(a.only_function or[]),family_guest_scope=dedicated)
        if a.runtime_families_only:
            if not more_runtime:raise ValueError('no integrated runtime family selected')
            if inputs()!=initial_inputs:raise ValueError('runtime test inputs changed during execution')
            proof={'result':'PASS','scope':'selected runtime/FS families only; not full-system acceptance',
                'C_kernel_sha256':initial_inputs['kernel'],'profile_sha256':initial_inputs['profile'],
                'case_records':sum(b['case_count']for b in more_runtime.values()),
                'logical_function_calls':sum(b['function_calls']for b in more_runtime.values()),
                'groups':{label:{k:v for k,v in batch.items()if k!='cases'}for label,batch in more_runtime.items()},
                'source_inputs':initial_inputs,'physical_device':False,'NAND_opened':False}
            (out/'runtime-service-family-validation.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({k:v for k,v in proof.items()if k not in('groups','source_inputs')},indent=2));return
        if a.gui_families_only:
            groups=additional_GUI_batches(guests,lookup,out,spec,only=set(a.only_function or[]))
            if not groups:raise ValueError('no integrated GUI family selected')
            if inputs()!=initial_inputs:raise ValueError('GUI test inputs changed during execution')
            proof={'result':'PASS','scope':'selected GUI family fixtures only; not full-system acceptance',
                'C_kernel_sha256':initial_inputs['kernel'],'profile_sha256':initial_inputs['profile'],
                'case_records':sum(b['case_count']for b in groups.values()),
                'logical_function_calls':sum(b['function_calls']for b in groups.values()),
                'intentional_differences':sum(len(b['intentional_differences'])for b in groups.values()),
                'input_domain_observations':sum(len(b['input_domain_observations'])for b in groups.values()),
                'groups':{label:{k:v for k,v in b.items()if k!='cases'}for label,b in groups.items()},
                'source_inputs':initial_inputs,'physical_device':False,'NAND_opened':False}
            (out/'GUI-service-family-validation.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({k:v for k,v in proof.items()if k not in('groups','source_inputs')},indent=2));return
        if a.dispatch_only:
            from test_gui_dispatch import exercise as dispatch_cases
            partial=dispatch_cases(guests,lookup,out,only=set(a.only_function or[]))
            from test_gui_consumer import exercise as consumer_cases
            consumer=consumer_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(consumer['per_function']);partial['cases'].extend(consumer['cases'])
            from test_gui_lifecycle import exercise as lifecycle_cases
            lifecycle=lifecycle_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(lifecycle['per_function']);partial['cases'].extend(lifecycle['cases'])
            from test_gui_control import exercise as control_cases
            controls=control_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(controls['per_function']);partial['cases'].extend(controls['cases'])
            from test_gui_default_keys import exercise as default_key_cases
            default_keys=default_key_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(default_keys['per_function']);partial['cases'].extend(default_keys['cases'])
            from test_gui_dialog import exercise as dialog_cases
            dialogs=dialog_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(dialogs['per_function']);partial['cases'].extend(dialogs['cases'])
            from test_gui_focus import exercise as focus_cases
            focus=focus_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(focus['per_function']);partial['cases'].extend(focus['cases'])
            from test_runtime_heap import exercise as heap_cases
            heap=heap_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(heap['per_function']);partial['cases'].extend(heap['cases'])
            from test_ros_sync import exercise as sync_cases
            sync=sync_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(sync['per_function']);partial['cases'].extend(sync['cases'])
            from test_ros_scheduler import exercise as scheduler_cases
            scheduler=scheduler_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(scheduler['per_function']);partial['cases'].extend(scheduler['cases'])
            from test_ros_irq import exercise as irq_cases
            irq=irq_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(irq['per_function']);partial['cases'].extend(irq['cases'])
            from test_ros_clock import exercise as clock_cases
            clock=clock_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(clock['per_function']);partial['cases'].extend(clock['cases'])
            from test_ros_wait import exercise as wait_cases
            wait=wait_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(wait['per_function']);partial['cases'].extend(wait['cases'])
            from test_ros_task_control import exercise as task_control_cases
            task_control=task_control_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(task_control['per_function']);partial['cases'].extend(task_control['cases'])
            from test_ros_task_lifecycle import exercise as task_lifecycle_cases
            task_lifecycle=task_lifecycle_cases(guests,lookup,out,only=set(a.only_function or[]))
            partial['per_function'].update(task_lifecycle['per_function']);partial['cases'].extend(task_lifecycle['cases'])
            more_ROS=additional_ROS_batches(guests,lookup,out,spec,only=set(a.only_function or[]))
            for batch in more_ROS.values():
                partial['per_function'].update(batch['per_function']);partial['cases'].extend(batch['cases'])
            receipt={'result':'PASS','scope':'selected dispatch fixtures only; not full-system acceptance',
                'C_kernel_sha256':sha(a.kernel),'profile_sha256':sha(profile),
                'cases':len(partial['cases']),'per_function':dict(partial['per_function'])}
            if not partial['cases']:raise ValueError('no dispatch cases selected')
            if inputs()!=initial_inputs:raise ValueError('test inputs changed during execution')
            (out/'selected-dispatch-validation.json').write_text(json.dumps(receipt,indent=2)+'\n')
            print(json.dumps(receipt,indent=2));return
        def check(short,args=(),mutations=(),wrapper=False,reply=0,label=''):
            name='native_gui_'+short;results=[]
            raw=bytes(rng.getrandbits(8)for _ in range(0x800));dc=bytearray(rng.getrandbits(8)for _ in range(88))
            struct.pack_into('<I',dc,84,FONT)
            initial=[(OBJ,raw),(0x2292a08,dc),(0x22930a0,bytes(range(64))),
                (0x2293118,bytes(rng.getrandbits(8)for _ in range(32))),(0x22932ec,struct.pack('<I',rng.getrandbits(32)))]+list(mutations)
            for index,g in enumerate(guests):
                for at,data in initial:g.remote.write(at,data)
                value,calls=g.run(lookup[index][name],args,short if wrapper else None,reply,
                    trap_at=lookup[index].get('native_gui_SendMessage',0x2038024))
                snapshot=[g.remote.read(at,n).hex()for at,n in [(OBJ,0x800),(0x2292a08,88),(0x22930a0,64),(0x2293118,32),(0x22932ec,4)]]
                results.append({'return':value,'calls':calls,'memory':snapshot})
            if any(r!=results[0]for r in results[1:]):
                (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'reply':reply,
                    'writes':[(hex(at),raw.hex())for at,raw in initial],'results':results},indent=2)+'\n')
                raise AssertionError(name+' '+label+'; see first-difference.json')
            counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
            if len(records)%400==0:print(f'GUI differential cases passed: {len(records)}',flush=True)
        getters=['IsWindow','GetWindowBkColor','GetWindowStyle','GetWindowExStyle','GetWindowCaption','GetWindowCallbackProc']
        for tag in [0,1,2,0x7fff,0x8001,0xffff,0x10001,0xffff0001]:
            for iteration in range(12):
                tag_write=(OBJ,struct.pack('<I',tag))
                for short in getters:check(short,[OBJ],[(tag_write)],label=f'tag-{tag}-{iteration}')
                for callback in [0,0x12345678,0xffffffff]:
                    check('SetWindowCallbackProc',[OBJ,callback],[tag_write],label=f'tag-{tag}-cb-{callback}-{iteration}')
                check('GetWindowRect',[OBJ,OUT],[tag_write],label=f'tag-{tag}-rect-{iteration}')
                check('GetClientRect',[OBJ,OUT],[tag_write],label=f'tag-{tag}-client-{iteration}')
        for short in getters:check(short,[0],label='null')
        for short in ['GetWindowRect','GetClientRect']:check(short,[0,OUT],label='null')
        check('SetWindowCallbackProc',[0,0x1234],label='null')
        for iteration in range(96):
            check('IsWindowEnabled',[OBJ],label=f'style-{iteration}')
            check('GetPrivateClientDC',[OBJ],label=f'private-dc-{iteration}')
            check('CheckInstantPaint',label=f'instant-{iteration}')
            check('GetDesktopRect',[OUT,OUT+4,OUT+8,OUT+12],label=f'desktop-{iteration}')
            check('GetDesktopRect',[OUT,OUT,OUT,OUT],label=f'desktop-alias-{iteration}')
            for dc in [0,OBJ]:
                fix=[(OBJ+84,struct.pack('<I',FONT))]
                for short in ['SetBkMode','SetTextColor','SetBrushColor']:
                    check(short,[dc,rng.getrandbits(32)],fix,label=f'dc-{dc}-{iteration}')
                check('SelectFont',[dc,rng.choice([0,FONT,0x12345678])],fix,label=f'font-{dc}-{iteration}')
                check('FontHeight',[dc],fix,label=f'height-{dc}-{iteration}')
            children=[OBJ+0x100,OBJ+0x200,OBJ+0x300]
            fix=[(OBJ+192,struct.pack('<I',children[0]))]
            for index,child in enumerate(children):
                fix.extend([(child+124,struct.pack('<I',100+index)),(child+208,struct.pack('<I',children[index+1]if index<2 else 0))])
            for ident in [0,100,101,102,103,0xffffffff]:check('GetDlgItem',[OBJ,ident],fix,label=f'child-{ident}-{iteration}')
        wrappers={
            'GetActiveWindow':[],'SetCapture':[OBJ],'GetCapture':[],'ReleaseCapture':[],
            'GetWindowText':[OBJ,OUT,255],'SetWindowText':[OBJ,OUT],
            'GetWindowClassInfo':[OBJ],'SetWindowClassInfo':[OBJ],
            'SetTimer':[OBJ,17,100],'KillTimer':[OBJ,17],'BroadcastMessage':[0x133,0xabcdef01,0x12345678]}
        for short,args in wrappers.items():
            for reply in [0,1,2,0x7fffffff,0x80000000,0xffffffff]:
                check(short,args,wrapper=True,reply=reply,label=f'message-return-{reply}')
        from test_gui_dispatch import exercise as dispatch_cases
        extra=dispatch_cases(guests,lookup,out)
        counts.update(extra['per_function']);records.extend(extra['cases'])
        from test_gui_consumer import exercise as consumer_cases
        consumer=consumer_cases(guests,lookup,out)
        counts.update(consumer['per_function']);records.extend(consumer['cases'])
        from test_gui_lifecycle import exercise as lifecycle_cases
        lifecycle=lifecycle_cases(guests,lookup,out)
        counts.update(lifecycle['per_function']);records.extend(lifecycle['cases'])
        from test_gui_control import exercise as control_cases
        controls=control_cases(guests,lookup,out)
        counts.update(controls['per_function']);records.extend(controls['cases'])
        from test_gui_default_keys import exercise as default_key_cases
        default_keys=default_key_cases(guests,lookup,out)
        counts.update(default_keys['per_function']);records.extend(default_keys['cases'])
        from test_gui_dialog import exercise as dialog_cases
        dialogs=dialog_cases(guests,lookup,out)
        counts.update(dialogs['per_function']);records.extend(dialogs['cases'])
        from test_gui_focus import exercise as focus_cases
        focus=focus_cases(guests,lookup,out)
        counts.update(focus['per_function']);records.extend(focus['cases'])
        from test_runtime_heap import exercise as heap_cases
        heap=heap_cases(guests,lookup,out)
        counts.update(heap['per_function']);records.extend(heap['cases'])
        from test_ros_sync import exercise as sync_cases
        sync=sync_cases(guests,lookup,out)
        counts.update(sync['per_function']);records.extend(sync['cases'])
        from test_ros_scheduler import exercise as scheduler_cases
        scheduler=scheduler_cases(guests,lookup,out)
        counts.update(scheduler['per_function']);records.extend(scheduler['cases'])
        from test_ros_irq import exercise as irq_cases
        irq=irq_cases(guests,lookup,out)
        counts.update(irq['per_function']);records.extend(irq['cases'])
        from test_ros_clock import exercise as clock_cases
        clock=clock_cases(guests,lookup,out)
        counts.update(clock['per_function']);records.extend(clock['cases'])
        from test_ros_wait import exercise as wait_cases
        wait=wait_cases(guests,lookup,out)
        counts.update(wait['per_function']);records.extend(wait['cases'])
        from test_ros_task_control import exercise as task_control_cases
        task_control=task_control_cases(guests,lookup,out)
        counts.update(task_control['per_function']);records.extend(task_control['cases'])
        from test_ros_task_lifecycle import exercise as task_lifecycle_cases
        task_lifecycle=task_lifecycle_cases(guests,lookup,out)
        counts.update(task_lifecycle['per_function']);records.extend(task_lifecycle['cases'])
        more_ROS=additional_ROS_batches(guests,lookup,out,spec)
        for batch in more_ROS.values():counts.update(batch['per_function']);records.extend(batch['cases'])
        historical_case_records=sum(counts.values())
        more_GUI=additional_GUI_batches(guests,lookup,out,spec)
        for batch in more_GUI.values():counts.update(batch['per_function']);records.extend(batch['cases'])
        for batch in more_runtime.values():counts.update(batch['per_function']);records.extend(batch['cases'])
        if inputs()!=initial_inputs:raise ValueError('test inputs changed during execution')
        require_complete_coverage(counts,records,spec,initial_inputs,out)
        if any('function'not in row or'label'not in row for row in records):raise AssertionError('combined oracle record lacks subject/label metadata')
        with gzip.open(out/'gui-cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
        report={'result':'PASS','C_kernel_sha256':initial_inputs['kernel'],'profile_sha256':initial_inputs['profile'],
            'C_sources_sha256':initial_inputs['sources'],'C_headers_sha256':initial_inputs['headers'],
            'C_data_sources_sha256':initial_inputs['data_sources'],
            'void_return_entries':sorted(f['name']for f in spec['functions']if f.get('return')=='void'),
            'cases':historical_case_records+sum(b['case_count']for b in more_GUI.values())+sum(b['case_count']for b in more_runtime.values()),
            'logical_function_calls':sum(counts.values()),'per_function':dict(counts),'C_functions_verified':len(counts),
            'intentional_input_observations_excluded_from_equality_cases':sum(len(b['intentional_differences'])+len(b['input_domain_observations'])for b in more_GUI.values())+sum(len(b['intentional_differences'])for b in more_runtime.values()),
            'original_linked_and_moved_C_equal':True,'callee_saved_registers_and_SP_preserved':True,
            'comparison_uses_per_API_contract_and_explicit_private_scratch_exclusions':True,
            'wrapper_arguments_and_defined_returns_equal':True,
            'dispatch_producer_consumer_cases':sum(extra['per_function'].values()),
            'message_consumer_pool_cases':sum(consumer['per_function'].values()),
            'window_queue_lifecycle_cases':sum(lifecycle['per_function'].values()),
            'control_lifecycle_cases':sum(controls['per_function'].values()),
            'default_procedure_key_cases':sum(default_keys['per_function'].values()),
            'dialog_modal_cases':sum(dialogs['per_function'].values()),
            'focus_default_dialog_cases':sum(focus['per_function'].values()),
            'heap_runtime_cases':sum(heap['per_function'].values()),
            'ROS_sync_cases':sum(sync['per_function'].values()),'ROS_sync_scope':sync['scope'],
            'ROS_scheduler_cases':sum(scheduler['per_function'].values()),'ROS_scheduler_scope':scheduler['scope'],
            'ROS_IRQ_cases':sum(irq['per_function'].values()),'ROS_IRQ_scope':irq['scope'],
            'ROS_clock_cases':sum(clock['per_function'].values()),'ROS_clock_scope':clock['scope'],
            'ROS_wait_cases':sum(wait['per_function'].values()),'ROS_wait_scope':wait['scope'],
            'ROS_task_control_cases':sum(task_control['per_function'].values()),'ROS_task_control_scope':task_control['scope'],
            'ROS_task_lifecycle_cases':sum(task_lifecycle['per_function'].values()),'ROS_task_lifecycle_scope':task_lifecycle['scope'],
            'heap_stateful_sequences':heap['stateful_sequences'],
            'heap_unbounded_cases_not_executed':heap['unsafe_unbounded_cases_not_executed'],
            'zero_count_unbounded_internal_loops_not_executed':heap['zero_count_unbounded_internal_loops_not_executed'],
            'GUI_message_backend':'per-implementation SendMessage trap for wrapper ABI; callback/allocator fixtures for dispatch; real GUI separate',
            'physical_device':False,'NAND_opened':False,'source_sha256':sha(config.SOURCE)}
        for label,batch in more_ROS.items():
            report[label+'_cases']=len(batch['cases']);report[label+'_scope']=batch['scope']
        for label,batch in more_GUI.items():
            report[label+'_cases']=batch['case_count'];report[label+'_function_calls']=batch['function_calls']
            report[label+'_scope']=batch['scope'];report[label+'_intentional_differences']=batch['intentional_differences']
            report[label+'_input_domain_observations']=batch['input_domain_observations']
        for label,batch in more_runtime.items():
            report[label+'_cases']=batch['case_count'];report[label+'_function_calls']=batch['function_calls']
            report[label+'_scope']=batch['scope'];report[label+'_intentional_differences']=batch['intentional_differences']
        (out/'system-C-differential-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        compact={k:v for k,v in report.items()if k not in ('heap_stateful_sequences','heap_unbounded_cases_not_executed')
                 and not k.endswith(('_scope','_intentional_differences','_input_domain_observations'))}
        compact['heap_stateful_sequence_count']=len(heap['stateful_sequences'])
        compact['heap_unbounded_case_count']=len(heap['unsafe_unbounded_cases_not_executed'])
        print(json.dumps(compact,indent=2))
    finally:
        from guest_cleanup import cleanup_resources,finish_cleanup
        primary_error=sys.exc_info()[1];cleanup_errors=[]
        if ownership is not None:
            try:
                owned=ownership.verify(lookup);owned['verification_stage']='after-exercise'
                owned['exercise_acceptance']='see separate actual test proof; this receipt verifies code identity only'
                (out/'module-ownership.json').write_text(json.dumps(owned,indent=2)+'\n',encoding='utf8')
            except BaseException as error:
                cleanup_errors.append({'kind':'ownership-final-verification','index':None,'error':repr(error)})
        cleanup_errors.extend(cleanup_resources(ownership=ownership,handles=timeout_handles,guests=guests))
        finish_cleanup(cleanup_errors,primary_error)
if __name__=='__main__':main()
