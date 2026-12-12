"""Local observer: execute the first real provider instruction, never stub a result."""
from test_system_c import OracleGuest
class ProviderRemote:
 def __init__(self,remote,entries):
  self.remote=remote;self.entries=dict(entries);self.rows=[];self.owned=set()
  try:
   for entry in self.entries:
    assert remote.command(f'Z0,{entry:x},2')=='OK';self.owned.add(entry)
  except BaseException:self.close();raise
 def __getattr__(self,name):return getattr(self.remote,name)
 def command(self,command):
  result=self.remote.command(command)
  if command!='c':return result
  while result.startswith(('T05','S05')):
   before=self.remote.regs();name=self.entries.get(before[16])
   if name is None:return result
   raw=self.remote.read(before[16],2).hex()
   step=self.remote.command('s');assert step.startswith(('T05','S05')),step
   after=self.remote.regs()
   self.rows.append({'provider':name,'entry':hex(before[16]),'entry_word':raw,'before':before,'after_first_real_instruction':after})
   result=self.remote.command('c')
  return result
 def close(self):
  for entry in sorted(tuple(self.owned)):
   assert self.remote.command(f'z0,{entry:x},2')=='OK';self.owned.remove(entry)
class ProviderGuest:
 def __init__(self,guest,remote):
  self.original=guest;self.remote=remote;self.void_entries=set(getattr(guest,'void_entries',set()))
 def __getattr__(self,name):return getattr(self.original,name)
 def run(self,*args,**kwargs):return OracleGuest.run(self,*args,**kwargs)
