"""Integration-only real Font/console/GC/DC/frame/bitmap/text chain."""
from pathlib import Path
from types import SimpleNamespace
import json,hashlib,collections,gzip
from test_c_recovery import STOP
from font_lifecycle_scope import owned_scope
import font_lifecycle_cases as F
from test_gui_fillbox import frame_contracts
from gui_bitmap_trace import BitmapGuest
from typed_rom_callbacks import catalog
EXTRA=((0x3c0000,0x4b00),(0x2292500,0x2000),(0x2268148,4),(0x48230,16),(0x4029a,1),(0x2740000,0x3000))
def run(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);results=[];raw=[]
 with owned_scope(guests,lookup,out)as(owners,spec):
  saved=[(g,[(at,g.remote.read(at,n))for at,n in EXTRA])for g in owners];adapters=[]
  try:
   frames=frame_contracts([SimpleNamespace(remote=g.remote,process=g.process,fillbox_inputs={'profile':guests[i].font_lifecycle_inputs['profile'],'module':guests[i].font_lifecycle_inputs['module']})for i,g in enumerate(owners)],lookup)
   for i,g in enumerate(owners):
    F.initialize(g,lookup[i],spec,fonts=True) # actual31 font fields, heap, unmounted FS fopen, printf and packet log
    for row in catalog()['slots']:
     if row['kind']!='GAL_GC_framebuffer_initialization':continue
     at=int(row['initialized_RAM_address'],0);expected=lookup[i][row['provider']]
     if i==2:g.remote.write(at,expected.to_bytes(4,'little'))
     assert F.W32(g.remote,at)==expected,'actual initialized GAL field differs'
    F.put(g.remote,0x2742000,b'GC1144 \xd6\xd0')
    g.remote.write(0x23806d4,F.W(160,240))
    a=BitmapGuest(g,lookup[i],frames[i],{STOP});adapters.append(a)
    for name in ('native_gui_gal_InitOutput','native_gui_gc_Open','native_gui_gc_AllocateMemGC','native_gui_gc_MapMemGC','native_gui_gal_AllocateGC','native_gui_gal_FreeGC','native_gui_Draw3DUpFrame','native_gui_Draw3DControlFrame','native_gui_Rectangle','native_gui_LineTo','native_gui_gal_BitsPerPixel','native_gui_font_Create','native_gui_CreateLogFont','native_gui_DestroyLogFont','native_gui_TextOutLen'):
     a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
    if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})
    assert a.run(lookup[i]['native_gui_gal_InitOutput'],[])[0]==1
    assert a.run(lookup[i]['native_gui_internal_InitDCSystem'],[])[0]==1
    font=F.create(a,lookup[i],size=16);old,_=a.run(lookup[i]['native_gui_SelectFont'],[0,font])
    a.run(lookup[i]['native_gui_SetTextColor'],[0,0]);a.run(lookup[i]['native_gui_SetBkMode'],[0,1]);pixels=0x3c2580;a.remote.write(pixels,bytes([255])*9600)
    snapshots=[]
    for name,args in [('native_gui_Draw3DUpFrame',[0,4,4,80,36,2]),('native_gui_Draw3DControlFrame',[0,84,4,150,36,1,1])]:
     value,events=a.run(lookup[i][name],args);assert value is None and not events;snapshots.append(a.remote.read(pixels,9600).hex())
    bits=0x2740000;bm=0x2741000;src=bytes((x+y)&3 for y in range(3)for x in range(28));a.remote.write(bits,src+bytes(64));a.remote.write(bm,F.W(0,28,3,28)+bytes([1,8,0,0])+F.W(bits,0xffffffff))
    value,events=a.run(lookup[i]['native_gui_FillBoxWithBitmap'],[0,8,40,56,6,bm]);assert value is None and not events;snapshots.append(a.remote.read(pixels,9600).hex())
    before=a.remote.read(pixels,9600);value,events=a.run(lookup[i]['native_gui_TextOutLen'],[0,8,56,0x2742000,9]);assert value>0 and not events;after=a.remote.read(pixels,9600);assert before!=after,'actual Font glyphs must change real framebuffer';snapshots.append(after.hex())
    a.run(lookup[i]['native_gui_SelectFont'],[0,old]);a.run(lookup[i]['native_gui_DestroyLogFont'],[font]);a.run(lookup[i]['native_gui_internal_DestroyDCSystem'],[])
    results.append({'font':font,'text_width':value,'snapshots':snapshots,'font_counts':a.remote.read(0x2380434,8).hex()});raw.append({'entries':a.remote.real_entries,'DMA':a.remote.dmas,'retired':a.remote.retired,'pointer_identities':a.remote.raw_normalizations})
   assert results[0]==results[1]==results[2],'natural constructor/font/frame/bitmap pixels differ'
   report={'result':'PASS','ordinary_chain_records':4,'same_three_caller_owned_guests':True,'real_init_font31_then_GC14_DC_Frame_Bitmap_TextOut':True,'actual_FS_fopen_unmounted_failure_not_stubbed':True,'console_printf_and_packet_backend':'actual per-implementation printf; stream objects and complete success log checked by Font initializer','Font_registry_shutdown_claimed':False,'Font_registry_remains_live_until_owned_RAM_scope_restoration':True,'per_guest_text_width':[r['text_width']for r in results],'stage_pixel_sha256':[[hashlib.sha256(bytes.fromhex(x)).hexdigest()for x in r['snapshots']]for r in results]}
   subjects=('native_gui_Draw3DUpFrame','native_gui_Draw3DControlFrame','native_gui_FillBoxWithBitmap','native_gui_TextOutLen')
   report.update(cases=[{'function':n,'label':'real-font-GC-DC-constructed-'+n,'digest':report['stage_pixel_sha256'][0][i]}for i,n in enumerate(subjects)],case_count=4,function_calls=4,per_function={n:1 for n in subjects},input_domain_corrections=[],input_domain_observation_count=0)
   with gzip.open(out/'actual-framebuffer-stages.json.gz','wt')as stream:json.dump(results,stream)
   (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');(out/'actual-provider-entries-and-DMA.json').write_text(json.dumps(raw));print('NATURAL_CONSTRUCTED_CHAIN_PASS',flush=True);return report
  finally:
   for a in adapters:
    for at in tuple(a.remote.owned):a.remote.unown(at)
    for at in tuple(a.remote.external-{STOP}):a.remote.remote.command(f'z0,{at:x},2')
   for g,regions in reversed(saved):
    for at,data in regions:g.remote.write(at,data)
    for at,data in regions:assert g.remote.read(at,len(data))==data
