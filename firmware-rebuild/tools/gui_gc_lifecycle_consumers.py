"""Consumers execute real constructors, heap/DC ownership and physical2bpp bitmap bodies."""

from pathlib import Path

from types import SimpleNamespace

import json,hashlib,collections

from test_gui_fillbox import frame_contracts

from gui_bitmap_trace import BitmapGuest

from test_c_recovery import STOP

A=0x2740000



def run(guests,lookup,inputs,out):

 out=Path(out);frames=frame_contracts([SimpleNamespace(remote=g.remote,process=g.process,fillbox_inputs={k:inp[k]for k in ('profile','module')})for g,inp in zip(guests,inputs)],lookup);adapters=[];records=[];counts=collections.Counter();results=[]

 def u32(g,a):return int.from_bytes(g.remote.read(a,4),'little')

 def put(g,a,*v):

  import struct

  g.remote.write(a,struct.pack('<'+'I'*len(v),*[x&0xffffffff for x in v]))

 try:

  for g,l,frame,inp in zip(guests,lookup,frames,inputs):adapters.append(BitmapGuest(g,l,frame,inp.get('existing_breakpoints',{STOP})))

  for i,g in enumerate(adapters):

   value,events=g.run(lookup[i]['native_gui_internal_InitDCSystem'],[]);assert value==1 and not events

  source=bytes((x+y)&3 for y in range(3)for x in range(28));bm=A+0xa00;src=A+0x1000

  for target in ['screen','compatible']:

   for key,width,height in [(0xffffffff,28,3),(2,28,3),(0xffffffff,56,6)]:

    per=[]

    for i,g in enumerate(adapters):

     # Re-run the actual new constructor, not hand-written GC state.

     assert g.run(lookup[i]['native_gui_gal_InitOutput'],[])[0]==1

     handle=0

     if target=='compatible':

      handle,events=g.run(lookup[i]['native_gui_CreateCompatibleDC'],[0]);assert handle and not events

     gc=u32(g,handle+16)if handle else u32(g,0x22925c0);pixels=u32(g,gc+68);pitch=u32(g,gc+24);size=u32(g,gc+28)

     assert(pitch,size)==((40,9600)if target=='screen'else(160,38400)),(target,pitch,size)

     g.remote.write(src,source+bytes(64));put(g,bm,0,28,3,28);g.remote.write(bm+16,bytes([1,8,0,0]));put(g,bm+20,src,key)

     before=g.remote.read(pixels,size);expected=bytearray(before)

     for y in range(height):

      sy=y if height==3 else(y*((65536//height)*3))>>16

      for x in range(width):

       sx=x if width==28 else(x*((65536//width)*28))>>16;color=source[sy*28+sx]

       if color==key:continue

       row_pitch=u32(g,0x23806d4)//4 if key==0xffffffff else pitch

       at=(4+y)*row_pitch+(4+x)//4;shift=(3-((4+x)&3))*2;expected[at]=(expected[at]&~(3<<shift))|((color&3)<<shift)

     value,events=g.run(lookup[i]['native_gui_FillBoxWithBitmap'],[handle,4,4,width,height,bm]);assert value is None and not events

     actual=g.remote.read(pixels,size);assert actual==expected,(target,key,width,height,'pixels')

     per.append(actual)

     if handle:g.run(lookup[i]['native_gui_DeleteCompatibleDC'],[handle])

    assert per[0]==per[1]==per[2],(target,key,width,height,'threeway-pixels')

    records.append({'function':'native_gui_gal_InitOutput','label':f'actual-{target}-constructed-bitmap-{key}-{width}-{height}','digest':hashlib.sha256(per[0]).hexdigest()});counts['native_gui_gal_InitOutput']+=1

  for i,g in enumerate(adapters):

   g.run(lookup[i]['native_gui_internal_DestroyDCSystem'],[])

   assert u32(g,0x231a7a0)==0 and u32(g,0x231a798)==A+0x10000,'constructor/DC resources leaked'

  (out/'consumer-provider-trace.json').write_text(json.dumps([{'entries':g.remote.real_entries,'DMA':g.remote.dmas,'retired_frames':g.remote.retired,'temporary_identities':g.remote.raw_normalizations}for g in adapters]))

  return records,counts

 finally:

  for g in adapters:

   for at in tuple(g.remote.owned):g.remote.unown(at)

   for at in tuple(g.remote.external-{STOP}):g.remote.remote.command(f'z0,{at:x},2')

