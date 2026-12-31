/* SPDX-License-Identifier: Apache-2.0
 * PEN exception rows, per-script label selection, and the writable overlay.
 * All structures are little endian. The PEN file and the overlay are
 * separate buffers. Native field names retain the recovered byte offsets. */
#include "native_pen_model.h"
#define PEN_FN(n) __attribute__((used,noinline,section(".c_" #n)))
typedef unsigned char byte;
typedef unsigned short word;

static unsigned read16(const byte *p)
{
    return (unsigned)p[0]|((unsigned)p[1]<<8);
}

static void write16(byte *p,unsigned v)
{
    p[0]=(byte)v;
    p[1]=(byte)(v>>8);
}

PEN_FN(native_pen_ApplyExceptionRows)
int native_pen_ApplyExceptionRows(const word *features,word *output,const word *limit,
                                  const native_pen_model_state *state)
{
    const byte *table=state->data84;
    int rows=(short)read16(table);
    int width=(short)read16(table+2);
    if(rows<=0 || width<0)return 0;
    unsigned threshold=*limit;
    const byte *selected=0;
    const byte *row=table+4;
    int dimensions=(short)state->field14;
    int count=(short)state->field126;
    /* Valid rows have a packed signed vector and twenty word-sized IDs.
     * The native inner loop is unrolled in groups of eight. */
    if(dimensions<0 || dimensions>width || (dimensions&7) || count>20)return 0;
    for(int i=0;i<rows;i++){
        unsigned cost=0;
        for(int j=0;j<dimensions;j++){
            int difference=(short)((int)features[j]-(signed char)row[2+j]);
            cost+=read16(state->data100+2*difference);
        }
        /* No best-score update. A later qualifying row takes precedence. */
        if(cost<=threshold && cost<6000)selected=row+2+width;
        if(i+1<rows)row+=width+42;
    }
    if(selected){
        for(int i=0;i<count;i++)output[i]=(word)(read16(selected+2*i)+1);
    }
    return 0;
}

static unsigned first_script(unsigned mask)
{
    if(mask&1u)return 1;
    if(mask&2u)return 2;
    return mask&4u;
}

static unsigned script_offset(unsigned script,unsigned available,unsigned entries)
{
    unsigned bytes=0;
    if(script>=2 && (available&1u))bytes+=2u*entries;
    if(script>=4 && (available&2u))bytes+=2u*entries;
    return bytes;
}

PEN_FN(native_pen_ConfigureOverlay)
int native_pen_ConfigureOverlay(int active,unsigned *directory,unsigned parameter,native_pen_context *ctx)
{
    native_pen_model_state *s=&ctx->model;
    byte *base=(byte *)directory;
    s->field0=(unsigned)base;
    s->field8=(word)active;
    s->field4=parameter;
    if(!s->field8)return 0;
    unsigned capacity;
    if(directory[0]!=40){
        capacity=500;
        directory[0]=40;
        directory[1]=1044u+500u*(unsigned)(int)(short)s->field14;
        directory[2]=directory[1]+2u*(unsigned)((int)(short)s->field44+1)+1000u;
        directory[3]=directory[2]+1000u*(unsigned)(int)(short)s->field80;
        for(unsigned i=4;i<=8;i++)directory[i]=directory[3];
        directory[9]=directory[8]+8;
        /* The first record shares offset 40 with a transient end marker. */
        directory[10]=directory[9];
        s->field64=(unsigned)(base+directory[0]);
        write16((byte *)s->field64,0);
        write16((byte *)s->field64+2,capacity);
        /* A fresh image does not set field68 until opened again or learned. */
        byte *descriptor=base+directory[8];
        s->field76=(unsigned)descriptor;
        if(s->data72){
            for(unsigned i=0;i<6;i++)descriptor[i]=s->data72[i];
        }else{
            write16(descriptor,0);
            write16(descriptor+2,768);
            write16(descriptor+4,1);
        }
    }else{
        s->field64=(unsigned)(base+40);
        capacity=read16(base+42);
        s->field68=s->field64+4+capacity*2;
        if(directory[8]==directory[9])return 4;
        s->field76=(unsigned)(base+directory[8]);
    }
    s->field36=s->field40=(unsigned)(base+directory[2]);
    unsigned script=first_script(s->field120);
    if(!script)return 0;
    unsigned available=read16((const byte *)s->field76+4);
    s->field40+=script_offset(script,available,capacity);
    return (available&script)?0:5;
}

PEN_FN(native_pen_SelectScript)
int native_pen_SelectScript(int mask,const unsigned *directory,native_pen_context *ctx)
{
    native_pen_model_state *s=&ctx->model;
    const byte *base=(const byte *)directory;
    s->field120=(word)mask;
    s->data32=base+directory[2];
    if(directory[8]==directory[9])return 4;
    s->data72=base+directory[8];
    unsigned script=first_script(s->field120);
    if(script){
        unsigned available=read16(s->data72+4);
        s->data32+=script_offset(script,available,s->field10);
        return (available&script)?0:5;
    }
    if(s->field8)native_pen_ConfigureOverlay((short)s->field8,(unsigned *)s->field0,s->field4,ctx);
    return 0;
}

PEN_FN(native_pen_LearnCandidate)
int native_pen_LearnCandidate(unsigned code,native_pen_context *ctx)
{
    native_pen_model_state *s=&ctx->model;
    int count=(short)s->field126;
    if(count<=0 || count>30)return 0;
    const byte *indices=ctx->working+512;
    const byte *labels=indices+2*count;
    int rank=0;
    while(rank<count && read16(labels+2*rank)!=(word)code)rank++;
    if(rank==count)return 0;
    unsigned candidate=read16(indices+2*rank);
    byte *overlay=(byte *)s->field0;
    byte *header=overlay+*(const unsigned *)overlay;
    s->field64=(unsigned)header;
    unsigned used=read16(header),capacity=read16(header+2);
    byte *order=header+4;
    byte *vectors=order+2u*capacity;
    s->field68=(unsigned)vectors;
    int input=(short)s->field12,dimensions=(short)s->field14;
    if(!capacity || used>capacity || input<0 || dimensions<0 || input+dimensions>768)return 0;
    unsigned slot=0;
    while(slot<used && read16((const byte *)s->field40+slot*2)!=(word)code)slot++;
    unsigned position;
    int fresh=slot==used;
    if(!fresh){
        position=0;
        while(position<used && read16(order+2*position)!=slot)position++;
        if(position>=capacity)return 0;
    }else if(used<capacity){
        position=used;
    }else{
        position=capacity-1;
        slot=read16(order+2*position);
        if(slot>=capacity)return 0;
    }

    const byte *projected=ctx->working+2*input;
    byte *vector=vectors+slot*(unsigned)dimensions;
    for(int i=0;i<dimensions;i++)vector[i]=(byte)(projected[2*i]+128u);
    if(fresh){
        for(int script=0;script<(short)s->field80;script++){
            const byte *source=s->data28+2u*(candidate+(unsigned)script*s->field10);
            byte *target=(byte *)s->field36+2u*(slot+(unsigned)script*capacity);
            write16(target,read16(source));
        }
    }
    /* MRU order is independent of the physical vector and label rows. */
    for(unsigned i=position;i>0;i--)write16(order+2*i,read16(order+2*i-2));
    write16(order,slot);
    if(fresh && used<capacity)write16(header,used+1);
    return 0;
}
