"""Caller-side lifecycle for hardware families whose state cannot be restored."""
from contextlib import contextmanager
from pathlib import Path
import hashlib,json,re

def hardware_family_disposal_required(module):
    """The fresh instance spans the complete family's ordered exercises."""
    family=getattr(module,'DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY',None)
    legacy=getattr(module,'DISPOSE_HARDWARE_GUESTS_AFTER_EXERCISE',None)
    if family is not None and legacy is not None and bool(family)!=bool(legacy):
        raise ValueError('conflicting irreversible-hardware disposal contracts')
    return bool(family if family is not None else legacy)

def family_input_context_attribute(module):
    name=getattr(module,'GUEST_INPUT_CONTEXT',None)
    if name is None:return None
    if not isinstance(name,str)or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*_inputs',name):
        raise ValueError('invalid dedicated family input-context attribute')
    if not getattr(module,'REQUIRED_FRESH_HARDWARE_GUESTS',False)or not hardware_family_disposal_required(module):
        raise ValueError('input context requires a dedicated disposed hardware family')
    return name

class DedicatedFamilyGuests:
    def __init__(self,constructor,original,candidate,options,spec,lookup,moved,binary,out,observer=None,*,primary=None,primary_binary=None):
        self.constructor=constructor;self.images=(Path(original),Path(candidate),Path(original))
        self.options=dict(options);self.spec=spec;self.lookup=lookup;self.moved=moved
        self.binary=Path(binary);self.out=Path(out);self.observer=observer
        self.primary=primary;self.primary_binary=primary_binary
        if len(lookup)!=3:raise ValueError('dedicated hardware family requires three namespaces')
        if hashlib.sha256(self.binary.read_bytes()).hexdigest()!=moved['sha256']:
            raise ValueError('dedicated hardware moved module hash differs')
    @contextmanager
    def __call__(self,label,module):
        if not re.fullmatch(r'[A-Za-z0-9_]+',label):raise ValueError('invalid hardware family label')
        if not getattr(module,'REQUIRED_FRESH_HARDWARE_GUESTS',False)or not hardware_family_disposal_required(module):
            raise ValueError('dedicated guest scope requires both irreversible-hardware lifecycle flags')
        folder=self.out/label;folder.mkdir(parents=True,exist_ok=True)
        guests=[];handles=[];primary_error=None;ownership=None
        forbid_physical=getattr(module,'REQUIRE_NO_PHYSICAL_INTERRUPTS',False)
        if not isinstance(forbid_physical,bool):raise ValueError('physical IRQ domain requirement must be boolean')
        physical_logs=[]
        try:
            for index,(image,name)in enumerate(zip(self.images,('original','linked-C','moved-C'))):
                options=dict(self.options)
                if forbid_physical:
                    arguments=tuple(options.get('qemu_args',()))
                    if '-d'in arguments or '-D'in arguments:raise ValueError('refusing to override caller QEMU logging')
                    irq_log=folder/(name+'-physical-IRQ.log')
                    options['qemu_args']=(*arguments,'-d','int','-D',str(irq_log))
                guest=self.constructor(image,folder,name,**options);guests.append(guest)
                if forbid_physical:
                    guest.physical_interrupt_log=irq_log;physical_logs.append((name,irq_log))
                guest.void_entries={self.lookup[index][f['name']]for f in self.spec['functions']if f.get('return')=='void'}
                guest.desktop_entry=self.lookup[index].get('native_gui_desktop_proc',0x2036518)
                if self.observer:handles.append(self.observer(guest,folder,index,label))
            if len({id(g)for g in guests})!=3 or len({id(g.remote)for g in guests})!=3:
                raise ValueError('hardware family did not receive distinct fresh guest instances')
            if self.primary is not None:
                from oracle_module_ownership import IsolatedModuleGuests
                from test_c_recovery import config
                ownership=IsolatedModuleGuests(guests,self.images,[None,self.primary,self.moved],
                    self.lookup,self.spec,self.moved['profile_sha256'],
                    [None,self.primary_binary,self.binary],config.QEMU)
            else:
                from oracle_module_placement import validate_moved_module_extents
                # Legacy standalone callers retain v1 disjoint placement.
                guests[2].remote.write(int(self.moved['address'],16),self.binary.read_bytes())
            context_name=family_input_context_attribute(module)
            if context_name is not None:
                from test_c_recovery import STOP
                for index,guest in enumerate(guests):
                    if hasattr(guest,context_name):raise ValueError('refusing existing dedicated family input context')
                    setattr(guest,context_name,{'profile':self.spec,'module':(None,self.primary,self.moved)[index],
                        'kernel':self.images[index],'breakpoints':frozenset({STOP}),'fresh_hardware_family':label})
            yield guests
            if ownership is not None:
                proof=ownership.verify(self.lookup);proof['verification_stage']='after-exercise'
                (folder/'module-ownership.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
        except BaseException as error:
            primary_error=error;raise
        finally:
            from guest_cleanup import cleanup_resources,finish_cleanup
            errors=cleanup_resources(ownership=ownership,handles=handles,guests=guests)
            physical_rows=[];domain_errors=[]
            for role,path in physical_logs:
                if not path.is_file():domain_errors.append({'kind':'missing-physical-IRQ-log','role':role,'path':str(path)});continue
                text=path.read_text(encoding='utf8',errors='replace')
                events=[line for line in text.splitlines()if 'IRQ vector='in line or 'NMI vector='in line]
                physical_rows.append({'role':role,'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'physical_vector_events':events,'process_closed_before_log_read':True})
                if events:domain_errors.append({'kind':'physical-IRQ-domain-violation','role':role,'events':events})
            if forbid_physical:
                (folder/'physical-interrupt-domain.json').write_text(json.dumps({'result':'PASS_ZERO_PHYSICAL_IRQ_NMI'if not domain_errors else'FAIL_PHYSICAL_INTERRUPT_DOMAIN','required':True,'logs':physical_rows,'errors':domain_errors,'ROS_ent_int_count_used_as_proof':False},indent=2)+'\n',encoding='utf8')
            errors.extend(domain_errors)
            report={'result':'PASS_DISPOSED'if not errors and primary_error is None else'FAILED_SCOPE_DISPOSED'if not errors else'CLEANUP_FAILURE',
              'family':label,'fresh_guests_created':len(guests),'caller_shared_guests_reused':False,
              'module_sha256':self.moved['sha256'],'hardware_snapshot_reversibility_claimed':False,
              'primary_error':None if primary_error is None else repr(primary_error),'cleanup_errors':errors}
            try:(folder/'dedicated-family-lifecycle.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
            except BaseException as error:errors.append({'kind':'lifecycle-report','index':None,'error':repr(error)})
            finish_cleanup(errors,primary_error)
