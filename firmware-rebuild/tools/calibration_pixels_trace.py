"""Precise calibration62/144 automatic objects; no old row guard relaxed.

The original and C object bounds come from actual decoded own frames. Entry,
source initializer bytes, per-row offsets, synchronous DMA and actual return
SP establish the identities. Only retired pointer fields use those identities.
"""
from gui_fillbox_trace import CopyRemote,BLIT,COPY,HW,STATE,DMA,u32
FILL='native_input_FillBufferRect';MONO='native_input_DrawMonoGlyph'
OWN={FILL:62,MONO:144}
def signed16(value):return(value&0x7fff)-(value&0x8000)
class CalibrationPixelsRemote(CopyRemote):
    def __init__(self,remote,lookup,frames,subjects):
        self.prior=set(getattr(remote,'owned',()));self.borrowed=set()
        super().__init__(remote,lookup,frames)
        self.standalone_DMA=[]
        for name in subjects:
            self.positive[lookup[name]]=name;self.add(lookup[name])
    def add(self,at):
        if at in self.prior and at not in self.external:
            self.owned.add(at);self.borrowed.add(at)
        else:super().add(at)
    def unown(self,at):
        if at in self.borrowed:self.owned.discard(at)
        else:super().unown(at)
    def entry(self,name,v):
        if name in OWN:
            self.real_entries.append(dict(function=name,PC=v[16],SP=v[18],register_args=list(v[6:10])))
            frame=self.frame[name];sp=v[18]
            owner=dict(id=len(self.retired)+len(self.active),entry_SP=sp,frame_first=sp-frame['machine_own_frame_max_bytes'],frame_end=sp-frame['saved_register_bytes'],return_PC=u32(self.remote,sp),active_DMA=0,sources=[],DMA=[],temporary_bytes=OWN[name],owner_function=name,calibration_object=True,source_base=None,rows=0)
            width=signed16(v[9]if name==FILL else u32(self.remote,sp+4));owner['width']=width
            if name==FILL:
                color=u32(self.remote,sp+8)&3;owner.update(color=color,expected_hex=(bytes([color*85])*62).hex(),pitch=0,initialized_bytes=62)
            else:
                count=signed16(u32(self.remote,sp+12));inversion=u32(self.remote,sp+16)&255
                assert 0<count<=72,'only actual normal bounded glyph source domain'
                source=self.remote.read(v[9],count);expanded=bytearray()
                for value in source:
                    for shift in(4,0):
                        nibble=(value>>shift)&15;pattern=0
                        for bit in range(4):
                            if nibble&(8>>bit):pattern|=3<<(6-2*bit)
                        expanded.append((~(inversion^pattern))&255)
                owner.update(expected_hex=bytes(expanded).hex(),pitch=((width+7)>>2)&~1,initialized_bytes=count*2)
            self.active.append(owner);self.watch(owner['return_PC'],'PutBox',owner);return
        if name==BLIT and self.active and self.active[-1].get('calibration_object'):
            self.real_entries.append(dict(function=name,PC=v[16],SP=v[18],register_args=list(v[6:10])))
            owner=self.active[-1];source=u32(self.remote,v[18]+4)
            if owner['source_base']is None:
                owner['source_base']=source
                assert owner['frame_first']<=source and source+owner['temporary_bytes']<=owner['frame_end'],('calibration source exceeds actual automatic frame',source,owner)
                assert self.remote.read(source,owner['initialized_bytes']).hex()==owner['expected_hex'],'actual array initializer differs from the bounded pixel expansion'
            expected_source=owner['source_base']+owner['pitch']*owner['rows']
            assert source==expected_source and v[9]==owner['width']&0xffffffff,'actual row source offset/width differs'
            consumed=(owner['width']+3)//4
            assert source+consumed<=owner['source_base']+owner['initialized_bytes'],'row consumed uninitialized original padding'
            owner['sources'].append(source);owner['rows']+=1;self.current=owner
            self.rows.append(dict(owner=owner['id'],source=source,entry_SP=v[18],width=v[9],pixels=v[6]));return
        if name==HW and not self.active:
            self.real_entries.append(dict(function=name,PC=v[16],SP=v[18],register_args=list(v[6:10])))
            src,dst,count,flags=v[6:10]
            assert dst==src+4 and count==0x257c and flags==0x77000000,'only the actual stock repeated-word clear uses standalone DMA'
            assert self.remote.read(src,4)==b'\xff'*4 and not(u32(self.remote,DMA+12)&1)
            row=dict(source=src,destination=dst,bytes=count,flags=flags,return_PC=u32(self.remote,v[18]))
            self.standalone_DMA.append(row);self.watch(row['return_PC'],'calibration-clear-DMA',row);return
        # Existing CopyRemote guard/CopyRow/DMA policies remain exact.
        if name==HW and self.active and self.active[-1].get('calibration_object'):
            owner=self.active[-1];src,_,count,_=v[6:10]
            if src in owner['sources']:
                assert owner['source_base']<=src and src+count<=owner['source_base']+owner['initialized_bytes'],'actual DMA exceeds initialized source bytes'
        super().entry(name,v)
    def returned(self,pc,v):
        pending=self.watches.get(pc,[])
        clear=[row for kind,row in pending if kind=='calibration-clear-DMA']
        if clear:
            self.watches[pc]=[(kind,row)for kind,row in pending if kind!='calibration-clear-DMA']
            for row in clear:
                assert not(u32(self.remote,DMA+12)&1),'actual clear DMA remained active'
                assert self.remote.read(row['destination'],row['bytes'])==b'\xff'*row['bytes'],'actual forward overlap did not propagate the initial white word'
                row['complete_before_return']=True
        super().returned(pc,v)
