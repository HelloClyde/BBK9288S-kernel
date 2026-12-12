"""Partial IME state/ROM-data consumers only; not full GUI/handwriting closure."""
from pathlib import Path
import os,sys,json,struct,collections,gzip
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S)

import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from test_messagebox_natural import NaturalRemote
P=0x2740000;OUT=P+512;CTX=P+1024
SUBJECTS=['native_gui_InitIme', 'native_gui_SetImeFilter', 'native_gui_GetCurIme', 'native_gui_GetImeFilter', 'native_gui_GetImeWindowRect', 'native_pen_ResetState', 'native_pen_SetWord5fb8', 'native_pen_SetWord5fbc', 'native_pen_AppendFourWords', 'native_pen_ContextSetWord1648', 'native_gui_ime_ReadCharacterTable', 'native_gui_ime_CopyCharacters', 'native_gui_ime_PinyinCount', 'native_gui_ime_BihuaCount', 'native_gui_ime_RelatedCount', 'native_gui_ime_FindPinyin', 'native_gui_ime_FindBihua', 'native_gui_ime_FindWubi', 'native_gui_ime_FindRelated', 'native_gui_ime_ResetCharacterPage']

def exercise(gs,ns,out,spec):
    results=[];counts=[];raw=D.config.SOURCE.read_bytes()[64:]
    for i,g in enumerate(gs):
        remote=g.remote;watch=NaturalRemote(remote);watch.failure=out/('old-entry-failure-'+str(i)+'.json');g.remote=watch
        for name in SUBJECTS:watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
        if i:watch.negative={int(x['start'],0)for x in spec['functions']}
        rows=[];r=watch
        def observe():
            return{'IME':r.read(0x22a420c,132).hex(),'global_0730_0743':r.read(0x2380730,20).hex(),
             'PEN_words':r.read(0x2305f70,88).hex(),'PEN_buffer':r.read(0x23067c4,4).hex(),
             'scratch':r.read(P,768).hex(),'context':r.read(CTX,2048).hex()}
        def run(name,args=(),label='',fix=()):
            for a,b in fix:r.write(a,b)
            value,events=g.run(ns[i][name],[v&0xffffffff for v in args]);assert not events,(name,events)
            row={'function':name,'label':label,'return':value,'state':observe()};rows.append(row)
            (out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
            return value
        try:
            r.write(P,bytes(4096));r.write(0x22a420c,bytes(132));r.write(0x2380730,bytes(20))
            r.write(0x2305f70,bytes(88));r.write(0x23067c4,W(0))
            run('native_gui_InitIme',label='first native initialization')
            run('native_gui_InitIme',label='repeat is idempotent')
            run('native_gui_GetCurIme');run('native_gui_GetImeFilter')
            for value in(1,15,0xc0,0x1ff):
                run('native_gui_SetImeFilter',[value],hex(value));run('native_gui_GetImeFilter')
            run('native_gui_GetImeWindowRect',[OUT],label='closed leaves destination unchanged',fix=[(OUT,b'\xa5'*16)])
            run('native_pen_ResetState',label='native storage reset')
            for value in(0,1,0x87654321):run('native_pen_SetWord5fb8',[value],hex(value))
            for value in(50,250,500):run('native_pen_SetWord5fbc',[value],str(value))
            for k in range(5):run('native_pen_AppendFourWords',[k,k+10,k+20,k+30],str(k))
            for value in(512,0x10001,65535):run('native_pen_ContextSetWord1648',[value,CTX],str(value))
            for offset,count in((0,0),(0,1),(0,10),(20,9),(120,10)):
                run('native_gui_ime_CopyCharacters',[offset,count,OUT],f'{offset}/{count}',[(OUT,b'\xa5'*24)])
            run('native_gui_ime_ReadCharacterTable',[32],label='real ROM scratch copy')
            for name,indices in(('native_gui_ime_PinyinCount',(0,1,25,219,438,439)),
                                 ('native_gui_ime_BihuaCount',(0,1,500,1325,1326)),
                                 ('native_gui_ime_RelatedCount',(0,1,1000,2963,2964))):
                for index in indices:run(name,[index],str(index))
            for index in(0,1,10,100,200,300,438,439):
                text=raw[0x196e74+67290+index*8:0x196e74+67290+index*8+6].split(b'\0')[0]
                offset=run('native_gui_ime_FindPinyin',[P,OUT],text.decode('ascii'),[(P,text+b'\0'+bytes(16)),(OUT,b'\xa5')])
                count=r.read(OUT,1)[0]
                if offset!=0xffffffff and count:run('native_gui_ime_CopyCharacters',[offset,min(10,count),OUT+32],'actual pinyin candidates')
            for text in(b'a',b'g',b'q',b'aa',b'qg',b'wq',b'z'):
                offset=run('native_gui_ime_FindWubi',[P,OUT],text.decode(),[(P,text+b'\0'+bytes(16)),(OUT,b'\xa5')])
                count=r.read(OUT,1)[0]
                if offset!=0xffffffff and count:run('native_gui_ime_CopyCharacters',[offset,min(10,count),OUT+32],'actual wubi candidates')
            for index in(0,1,100,500,1000,1325,1326):
                text=raw[0x196e74+195758+index*7:0x196e74+195758+index*7+5].split(b'\0')[0]
                offset=run('native_gui_ime_FindBihua',[P,OUT],text.decode(),[(P,text+b'\0'+bytes(16)),(OUT,b'\xa5')])
                count=r.read(OUT,1)[0]
                if offset!=0xffffffff and count:run('native_gui_ime_CopyCharacters',[offset,min(10,count),OUT+32],'actual bihua candidates')
            for index in(0,1,100,1500,2964):
                code=int.from_bytes(raw[0x196e74+120+index*4:0x196e74+122+index*4],'little')
                offset=run('native_gui_ime_FindRelated',[code,OUT],hex(code),[(OUT,b'\xa5')])
                count=r.read(OUT,1)[0]
                if offset!=0xffffffff and count:run('native_gui_ime_CopyCharacters',[offset,min(10,count),OUT+32],'actual related candidates')
            run('native_gui_ime_ResetCharacterPage',label='real default candidate reset')
            results.append(rows);counts.append(dict(collections.Counter(x['function']for x in watch.real_entries)))
            assert all(counts[-1].get(n,0)>0 for n in SUBJECTS)
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
            with gzip.open(out/('entry-trace-'+str(i)+'.json.gz'),'wt')as f:json.dump(watch.real_entries,f)
            print('PARTIAL IME IMPLEMENTATION',i,'steps',len(rows),flush=True)
        finally:
            for at in tuple(watch.owned):watch.unown(at)
            g.remote=remote
    for step,records in enumerate(zip(*results)):
        if not records[0]==records[1]==records[2]:
            (out/'first-difference.json').write_text(json.dumps({'step':step,'records':records},indent=2)+'\n');raise AssertionError(('three-way difference',step,records[0]['function'],records[0]['label']))
    assert counts[0]==counts[1]==counts[2]
    receipt={'result':'PASS_PARTIAL_STATE_AND_CHARACTER_TABLE_C_ONLY','steps':len(results[0]),'all20_actual_entries_executed':True,'actual_entry_counts':counts[0],'returns_outputs_or_PC_substituted':False,'old_selected_native_bodies_reached':False,'whole_IME_GUI_or_handwriting_closure':False,'physical_tested':False}
    (out/'partial20-validation.json').write_text(json.dumps(receipt,indent=2)+'\n');return results[0]

D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
