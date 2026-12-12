"""Local Combo/Edit oracle adapter; callers retain guest, RAM and breakpoint ownership."""
from contextlib import contextmanager
from test_c_recovery import STACK,STOP
from test_system_c import OracleGuest,RET
from console_state import CONSOLE_RANGES,require_console

RAM_RANGES=((0,256),(0x26c0000,0x4000),(0x26d0000,0x10000),(0x2740000,0x10000),
    (0x2292500,0x2000),(0x2380500,0x400),(0x2380248,16),
    (0x2268270,4),(0x226814c,4),(0x231a790,20),(0x2268278,4),(0x2319ef4,12),
    (0x2319e00,2),(STACK-4096,4608),(RET,2))+CONSOLE_RANGES

class _Remote:
    def __init__(self,remote,borrowed):
        self.remote=remote;self.borrowed=frozenset(borrowed);self.owned=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,command):
        if command.startswith(('Z0,','z0,')):
            parts=command.split(',');assert len(parts)==3 and parts[2]=='2'
            address=int(parts[1],16)
            if address in self.borrowed:return 'OK'
            if command.startswith('Z0,'):
                if address in self.owned:return 'OK'
                result=self.remote.command(command)
                if result=='OK':self.owned.add(address)
                return result
            assert address in self.owned,('unowned breakpoint removal',hex(address))
            result=self.remote.command(command)
            if result=='OK':self.owned.remove(address)
            return result
        return self.remote.command(command)
    def cleanup(self):
        for address in sorted(tuple(self.owned)):
            assert self.remote.command(f'z0,{address:x},2')=='OK'
            self.owned.remove(address)

class _Guest:
    def __init__(self,guest,remote):
        self.original=guest;self.remote=remote
        self.void_entries=set(getattr(guest,'void_entries',set()))
    def __getattr__(self,name):return getattr(self.original,name)
    def run(self,*args,**kwargs):return OracleGuest.run(self,*args,**kwargs)

@contextmanager
def owned_scope(guests,lookup,family):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('Combo/Edit requires three caller-owned guests')
    snapshots=[];adapters=[]
    try:
        for index,guest in enumerate(guests):
            inputs=getattr(guest,'combo_edit_inputs',None)
            if not isinstance(inputs,dict)or set(inputs)!={'profile','module','breakpoints'}:
                raise ValueError('caller must set combo_edit_inputs: profile/module/breakpoints')
            spec=inputs['profile'];functions={f['name']:f for f in spec['functions']}
            require_console(spec,lookup[index],inputs['module'])
            if not set(family)<=functions.keys():raise ValueError('partial Combo/Edit provider family')
            if index==0:
                if inputs['module']is not None:raise ValueError('factory module must be None')
                for name in family:
                    if lookup[index][name]!=int(functions[name]['start'],16):raise ValueError('factory lookup mismatch')
            else:
                module=inputs['module'];base=int(module['address'],16);end=base+module['bytes']
                if any(base<at+size and at<end for at,size in RAM_RANGES):raise ValueError('module overlaps Combo/Edit fixtures')
                for name in family:
                    actual=int(module['symbols'][name],16)
                    if actual!=lookup[index][name]or not base<=actual<end:raise ValueError('linked lookup mismatch')
            borrowed=frozenset(inputs['breakpoints'])
            if STOP not in borrowed:raise ValueError('caller must own the standard STOP breakpoint')
            namespace=dict(vars(guest));remote=_Remote(guest.remote,borrowed)
            saved=[(at,guest.remote.read(at,size))for at,size in RAM_RANGES]
            registers=list(guest.remote.regs())
            snapshots.append((guest,remote,saved,registers,namespace))
            adapters.append(_Guest(guest,remote))
        yield adapters
    finally:
        for guest,remote,saved,registers,namespace in reversed(snapshots):
            remote.cleanup()
            for at,data in reversed(saved):guest.remote.write(at,data)
            guest.remote.setregs(registers)
            assert list(guest.remote.regs())==registers,'Combo/Edit register restore'
            for at,data in saved:assert guest.remote.read(at,len(data))==data,'Combo/Edit RAM restore'
            assert vars(guest).keys()==namespace.keys()and all(vars(guest)[k]is v for k,v in namespace.items()),'caller namespace changed'
