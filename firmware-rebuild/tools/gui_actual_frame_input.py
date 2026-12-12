"""Actual recovered Frame entry observations; no return, PC or pixel fixture."""
ENTRIES={0x200cf54:('native_gui_Draw3DControlFrame','Draw3DControlFrame',7),
         0x20209c8:('native_gui_Rectangle','Rectangle',5),
         0x2038996:('native_gui_Draw3DUpFrame','Draw3DUpFrame',6),
         0x2038a9c:('native_gui_Draw3DDownFrame','Draw3DDownFrame',6),
         0x2038d22:('native_gui_Draw3DBorder','Draw3DBorder',5),
         0x2037284:('native_gui_TerminateGUI','TerminateGUI',0)}

def observe_actual_entries(g,lookup,F,primitives,handlers,observers,args):
    for original,(provider,label,count)in ENTRIES.items():
        if primitives.get(original)!=(label,count):raise ValueError('actual Frame fixture entry contract differs: '+provider)
        if provider not in lookup:raise ValueError('missing actual recovered provider: '+provider)
        if original not in handlers:raise ValueError('expected old renderer fixture missing: '+provider)
        del handlers[original]
        def observe(remote,registers,provider=provider,label=label,count=count):
            if not hasattr(g,'actual_frame_entries'):g.actual_frame_entries=[]
            g.actual_frame_entries.append({'provider':provider,'PC':hex(registers[16]),'actual_entry':hex(lookup[provider]),'return_or_PC_fixture':False})
            assert registers[16]==lookup[provider]
            return {'backend':label,'args':args(registers,count),'instant':F.u32(remote,F.INSTANT)}
        observers[lookup[provider]]=observe
