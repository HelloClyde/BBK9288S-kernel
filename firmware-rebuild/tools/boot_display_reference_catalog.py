"""Exact stock20060802 boot-copied display provider and CALL selectors.

This is source provenance/relocation validation, not code installation and
never executes the original payload. Ordinary numeric74 is not a code pointer.
"""
import hashlib
KERNEL_SHA='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
PAYLOAD_SHA='3afd214fd63ea6f1be73f3a33a4d9afdd0fb0429f25fb8fad848875a2af48383'
def validated_boot_references(spec,raw,memory):
    selected=[f for f in spec['functions']if f.get('proven_runtime_entry_aliases')]
    if not selected:return {},[]
    if len(selected)!=1:raise ValueError('unqualified additional low-entry provider')
    f=selected[0]
    if(f['name'],f['start'],f['end'],f['source'])!=('native_input_RotatePortraitScreen','0x2001bfc','0x2001cd6','input_iram_rotation.c'):raise ValueError('wrong boot display source/range')
    if f['proven_runtime_entry_aliases']!=['0x74']:raise ValueError('wrong runtime display alias')
    if hashlib.sha256(raw).hexdigest()!=KERNEL_SHA:raise ValueError('wrong boot source kernel')
    payload=raw[64+0x1b98:64+0x1ce6]
    if len(payload)!=334 or hashlib.sha256(payload).hexdigest()!=PAYLOAD_SHA:raise ValueError('boot-copy payload fingerprint differs')
    expected={'source_first':'0x2001b98','source_end':'0x2001ce6','destination_first':'0x10','destination_end':'0x15e','initializer':'0x200468a','copier':'0x2004768','ROM_source_entry':'0x2001bfc','payload_sha256':PAYLOAD_SHA}
    if f.get('boot_copy_source')!=expected:raise ValueError('boot source/profile provenance differs')
    patterns={0x20046b8:(0x22f6,(0,16)),0x20046be:(0x22f7,(4096,7064)),0x20046c4:(0x22f8,(0,334))}
    for at,(word,ext)in patterns.items():
        i=memory.decode(at)
        if(i.word,i.ext)!=(word,ext):raise ValueError('boot copy argument constructor changed')
    init=memory.trace(0x200468a);copy=memory.trace(0x2004768)
    if[site['address']for site in init['calls'].get(0x2004768,[])]!=['0x20046ca']:raise ValueError('boot copy real call changed')
    expected_copy=[0x217a,0x356a,0x6418,0x08fd,0x0640]
    actual_copy=[i.word for i in sorted(copy['instructions'].values(),key=lambda i:i.address)]
    if actual_copy!=expected_copy or any(i.ext for i in copy['instructions'].values())or copy['calls']or copy['unresolved']or copy['external_transfers']:raise ValueError('boot copier is not the exact full forward byte loop')
    calls={};proof=[]
    for owner,expected_calls in((0x2005ce6,[0x2005d50]),(0x2006d8c,[0x2006e48]),(0x2007124,None)):
        flow=memory.trace(owner);sites=flow['calls'].get(0x74,[])
        actual=[int(r['address'],0)for r in sites]
        if expected_calls is not None and actual!=expected_calls:raise ValueError('boot display known CFG CALL set changed')
        if expected_calls is None and len(actual)!=1:raise ValueError('MemToScreen must have one exact display CALL')
        for at in actual:
            i=flow['instructions'][at]
            if i.base!='call'or i.delayed or len(i.ext)!=2 or i.target!=0x74:raise ValueError('boot display CALL encoding differs')
            calls[at]=0x74;proof.append({'caller_entry':hex(owner),'call_site':hex(at),'original_target':'0x74','EXT':list(i.ext),'word':hex(i.word),'native_CFG_verified':True,'new_ordinary_callee_arguments':[]})
    if len(calls)!=3:raise ValueError('duplicate/extra boot display call')
    return calls,[{'provider':f['name'],'legacy_entry':'0x74','copy_payload_bytes':334,'payload_sha256':PAYLOAD_SHA,'source_provenance':'200468A exact arguments -> actual2004768 forward byte loop -> IRAM10..15E','only_proven_call_sites':proof,'all_low_numeric_immediates_and_unqualified_matches_left_unchanged':True}]
