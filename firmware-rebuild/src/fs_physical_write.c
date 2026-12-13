/* Complete original WriteRange FTL policies. Protocol calls below remain real,
 * typed live-slot calls with explicit OPEN hardware suppliers, never stubs. */
#include "native_fs_physical_write.h"
#define WRITE_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define WW(a) (*(volatile unsigned *)(a))
#define WH(a) (*(volatile unsigned short *)(a))
#define WB(a) (*(volatile unsigned char *)(a))
#define WSLOTS (*(volatile native_fs_ftl_slots *)0x2308b90u)
/* Each expression loads the actual callback before evaluating volatile frame
 * arguments, matching the original fresh target load. These are typed ordinary
 * C calls; no erased function prototype or native-address cast is used. */
#define READ_DATA(s,p) __extension__({native_fs_ftl_read_proc fn=WSLOTS.read_data;fn((s),(unsigned char *)(p));})
#define READ_SPARE(s,p) __extension__({native_fs_ftl_read_proc fn=WSLOTS.read_spare;fn((s),(unsigned char *)(p));})
#define PROGRAM_DATA(s,p) __extension__({native_fs_ftl_program_proc fn=WSLOTS.program_data;fn((s),(const unsigned char *)(p));})
#define PROGRAM_SPARE(s,p) __extension__({native_fs_ftl_program_proc fn=WSLOTS.program_spare;fn((s),(const unsigned char *)(p));})
#define COPY_BACK(d,s,n) __extension__({native_fs_ftl_copyback_proc fn=WSLOTS.copy_back;fn((d),(s),(n));})
#define ERASE_BLOCK(b) __extension__({native_fs_ftl_block_proc fn=WSLOTS.erase_block;fn((b));})
#define CHECK_BLANK(b) __extension__({native_fs_ftl_block_proc fn=WSLOTS.check_blank;fn((b));})

static __attribute__((always_inline)) inline void init_spare(volatile native_fs_write_frame *f)
{(void)native_runtime_memset((unsigned)f->workspace,255,16);}
static __attribute__((always_inline)) inline void write_parity(volatile native_fs_write_frame *f)
{
    unsigned parity=f->encoded_parity;
    f->workspace[11]=(unsigned char)parity;f->workspace[6]=(unsigned char)parity;
    f->workspace[12]=(unsigned char)(parity>>8);f->workspace[7]=(unsigned char)(parity>>8);
}
static __attribute__((always_inline)) inline void reset_ecc(volatile native_fs_write_frame *f)
{
    f->workspace[10]=255;f->workspace[9]=255;f->workspace[8]=255;
    f->workspace[15]=255;f->workspace[14]=255;f->workspace[13]=255;
}
static __attribute__((always_inline)) inline void snapshot_ecc(volatile native_fs_write_frame *f)
{
    f->workspace[8]=WB(0x300108u);f->workspace[9]=WB(0x300109u);f->workspace[10]=WB(0x300107u);
    f->workspace[13]=WB(0x300105u);f->workspace[14]=WB(0x300106u);f->workspace[15]=WB(0x300104u);
}
static __attribute__((always_inline)) inline void save_ecc0(volatile unsigned *field)
{
    *field=WB(0x300105u);
    unsigned middle=(unsigned)WB(0x300106u)<<8;
    unsigned value=*field|middle;
    value|=(unsigned)WB(0x300104u)<<16;
    *field=value;
}
static __attribute__((always_inline)) inline void save_ecc1(volatile unsigned *field)
{
    *field=WB(0x300108u);
    unsigned middle=(unsigned)WB(0x300109u)<<8;
    unsigned value=*field|middle;
    value|=(unsigned)WB(0x300107u)<<16;
    *field=value;
}
static __attribute__((always_inline)) inline unsigned sample_ecc1(void)
{
    unsigned value=WB(0x300108u);
    value|=(unsigned)WB(0x300109u)<<8;
    value|=(unsigned)WB(0x300107u)<<16;
    return value;
}
static __attribute__((always_inline)) inline void put_ecc1(volatile native_fs_write_frame *f,unsigned value)
{f->workspace[8]=(unsigned char)value;f->workspace[9]=(unsigned char)(value>>8);f->workspace[10]=(unsigned char)(value>>16);}
static __attribute__((always_inline)) inline void put_ecc0(volatile native_fs_write_frame *f,unsigned value)
{f->workspace[13]=(unsigned char)value;f->workspace[14]=(unsigned char)(value>>8);f->workspace[15]=(unsigned char)(value>>16);}
static __attribute__((always_inline)) inline void clear_pending(volatile native_fs_write_frame *f)
{f->workspace[7]&=127;f->workspace[12]&=127;}

WRITE_FN(native_fs_WritePhysicalRange)
int native_fs_WritePhysicalRange(unsigned first,unsigned inclusive_last,unsigned input_address)
{
    volatile native_fs_write_frame f;
    f.input_start=input_address;
    unsigned shift=WB(0x2308bc0u)&31u;
    f.logical_block=first>>shift;
    unsigned offset_mask=(unsigned)WH(0x2308bbcu)-1u;
    f.first_offset=(unsigned short)(first&offset_mask);
    f.last_offset=(unsigned short)(inclusive_last&offset_mask);
    f.current_input=f.input_start;
    f.rewrite_damage=0;
    if(first>inclusive_last)return -1;
    unsigned count=inclusive_last-first+1u;
    if(count>WW(0x2308bbcu))return -1;
    unsigned forward=WW(0x23918ccu);
    f.old_or_allocated_block=WH(forward+f.logical_block*2u);
    f.encoded_parity=(unsigned short)native_fs_EncodeBlockParity((unsigned short)f.logical_block);
    unsigned old=f.old_or_allocated_block;
    if(old==0){
        unsigned allocated=native_fs_FindFreePhysicalBlock(old);
        f.old_or_allocated_block=allocated;
        if(allocated==0xffffu)return -1;
        unsigned inverse=WW(0x23918d0u);
        WH(inverse+f.old_or_allocated_block*2u)=(unsigned short)f.encoded_parity;
        forward=WW(0x23918ccu);
        WH(forward+f.logical_block*2u)=(unsigned short)f.old_or_allocated_block;
        shift=WB(0x2308bc0u)&31u;
        unsigned base=f.old_or_allocated_block<<shift;
        init_spare(&f);write_parity(&f);
        if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.workspace[1]=0;
        for(unsigned page=f.first_offset;(int)page<=(int)f.last_offset;++page){
            reset_ecc(&f);
            if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
            if(PROGRAM_DATA(base+page,f.current_input)!=0)goto mark_primary_failure;
            snapshot_ecc(&f);
            if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
            f.current_input+=512u;
        }
        return 0;
    }

    shift=WB(0x2308bc0u)&31u;
    unsigned old_base=f.old_or_allocated_block<<shift;
    unsigned must_replace=0;
    for(unsigned page=f.first_offset;(int)page<=(int)f.last_offset;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.workspace[1]!=255){must_replace=1;break;}
    }
    if(!must_replace){
        init_spare(&f);f.workspace[1]=0;write_parity(&f);
        f.current_input=f.input_start;
        for(unsigned page=f.first_offset;(int)page<=(int)f.last_offset;++page){
            reset_ecc(&f);
            if(PROGRAM_SPARE(old_base+page,f.workspace)!=0){f.rewrite_damage=1;break;}
            if(PROGRAM_DATA(old_base+page,f.current_input)!=0){f.rewrite_damage=1;break;}
            snapshot_ecc(&f);
            int status=PROGRAM_SPARE(old_base+page,f.workspace);
            /* Original increments page in this call's status-branch slot; no
             * reader of that dead page value follows the failure exit. */
            if(status!=0){f.rewrite_damage=1;break;}
            f.current_input+=512u;
        }
        if(f.rewrite_damage==0)return 0;
    }
    f.replacement_block=native_fs_FindFreePhysicalBlock(f.old_or_allocated_block);
    if(f.replacement_block==0xffffu)return -1;
    unsigned tagged=f.replacement_block&0x80000000u;
    if(!tagged){
        f.saved_ecc0_plain=0xffffffu;f.saved_ecc1_plain=0xffffffu;
        (void)native_runtime_memset((unsigned)(f.workspace+16),1,WW(0x2308bbcu));
        for(unsigned page=0;(int)page<(int)f.first_offset;++page){
            (void)READ_SPARE(old_base+page,f.workspace);
            if(f.workspace[1]!=255&&f.workspace[2]==255){
                unsigned scratch=WW(0x23918d4u);
                (void)READ_DATA(old_base+page,scratch+page*512u);
            }else f.workspace[16u+page]=0;
        }
        for(unsigned page=f.last_offset+1u;page<WW(0x2308bbcu);++page){
            (void)READ_SPARE(old_base+page,f.workspace);
            if(f.workspace[1]!=255&&f.workspace[2]==255){
                unsigned scratch=WW(0x23918d4u);
                (void)READ_DATA(old_base+page,scratch+page*512u);
            }else f.workspace[16u+page]=0;
        }
        init_spare(&f);f.workspace[1]=0;write_parity(&f);
        unsigned source=f.input_start;
        unsigned destination=WW(0x23918d4u)+f.first_offset*512u;
        unsigned words=(f.last_offset-f.first_offset+1u)<<7;
        while(words){unsigned value=WW(source);source+=4u;WW(destination)=value;destination+=4u;--words;}
        shift=WB(0x2308bc0u)&31u;
        unsigned base=f.replacement_block<<shift;
        f.workspace[7]|=128;f.workspace[12]|=128;
        if(!f.workspace[16])f.workspace[1]=255;
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.workspace[1]=0;clear_pending(&f);
        for(unsigned page=0;page<WW(0x2308bbcu);++page){
            if(!f.workspace[16u+page])continue;
            reset_ecc(&f);
            if(page&&PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
            unsigned scratch=WW(0x23918d4u);
            if(PROGRAM_DATA(base+page,scratch+page*512u)!=0)goto mark_primary_failure;
            if(page){snapshot_ecc(&f);if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;}
            else{save_ecc0(&f.saved_ecc0_plain);save_ecc1(&f.saved_ecc1_plain);}
        }
        f.workspace[1]=255;
        put_ecc1(&f,f.saved_ecc1_plain);put_ecc0(&f,f.saved_ecc0_plain);
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        goto cleanup_original;
    }

    f.replacement_block&=0x7fffffffu;
    unsigned family=WW(0x2308bb8u);
    if(family==0){
        f.saved_ecc0_smallcopyback=0xffffffu;
        unsigned saved_second=0xffffffu;
        init_spare(&f);
        unsigned parity=f.encoded_parity;
        f.workspace[11]=(unsigned char)parity;f.workspace[6]=(unsigned char)parity;
        unsigned high=(parity>>8)|128u;
        f.source_block_sector=old_base;
        shift=WB(0x2308bc0u)&31u;
        unsigned base=f.replacement_block<<shift;
        f.workspace[7]=(unsigned char)high;f.workspace[12]=(unsigned char)high;
        if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.workspace[1]=0x5a;
        if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
        clear_pending(&f);
        if(f.first_offset){
            unsigned scratch=WW(0x23918d4u);
            (void)READ_DATA(f.source_block_sector,scratch);
            (void)READ_SPARE(f.source_block_sector,f.workspace+272);
            if(PROGRAM_SPARE(base,f.workspace+272)!=0)goto mark_primary_failure;
            scratch=WW(0x23918d4u);
            if(PROGRAM_DATA(base,scratch)!=0)goto mark_primary_failure;
            unsigned first_page=f.first_offset;
            if(first_page>1&&COPY_BACK(base+1u,f.source_block_sector+1u,first_page-1u)==-1)goto mark_primary_failure;
        }
        for(unsigned page=f.first_offset;(int)page<=(int)f.last_offset;++page){
            reset_ecc(&f);
            if(page!=f.first_offset&&PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
            if(PROGRAM_DATA(base+page,f.current_input)!=0)goto mark_primary_failure;
            f.current_input+=512u;
            if(page!=f.first_offset){snapshot_ecc(&f);if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;}
            else{save_ecc0(&f.saved_ecc0_smallcopyback);saved_second=sample_ecc1();}
        }
        unsigned after=f.last_offset+1u;
        if((int)after<=31&&COPY_BACK(base+f.last_offset+1u,f.source_block_sector+f.last_offset+1u,31u-f.last_offset)==-1)goto mark_primary_failure;
        f.workspace[1]=0;
        put_ecc1(&f,saved_second);put_ecc0(&f,f.saved_ecc0_smallcopyback);
        if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
        goto cleanup_original;
    }

    f.saved_ecc0_largecopyback=0xffffffu;f.saved_ecc1_largecopyback=0xffffffu;
    f.aligned_first=0;f.aligned_after=256;
    unsigned first_page=f.first_offset;
    if(first_page>3)f.aligned_first=first_page&0xfffcu;
    unsigned last_page=f.last_offset;
    if(last_page<=251)f.aligned_after=(unsigned short)((last_page&0xfffcu)+4u);
    (void)native_runtime_memset((unsigned)(f.workspace+16),1,256);
    unsigned compact=WW(0x23918d4u);
    for(unsigned page=f.aligned_first;(int)page<(int)f.first_offset;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.workspace[1]!=255){(void)READ_DATA(old_base+page,compact);compact+=512u;}
        else f.workspace[16u+page]=0;
    }
    for(unsigned page=f.last_offset+1u;(int)page<(int)f.aligned_after;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.workspace[1]!=255){(void)READ_DATA(old_base+page,compact);compact+=512u;}
        else f.workspace[16u+page]=0;
    }
    init_spare(&f);
    unsigned parity=f.encoded_parity;
    f.workspace[11]=(unsigned char)parity;f.workspace[6]=(unsigned char)parity;
    unsigned high=(parity>>8)|128u;
    f.source_block_sector=old_base;
    shift=WB(0x2308bc0u)&31u;
    unsigned base=f.replacement_block<<shift;
    f.workspace[7]=(unsigned char)high;f.workspace[12]=(unsigned char)high;
    if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
    f.workspace[1]=0x5a;
    if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
    clear_pending(&f);
    if(f.aligned_first){
        for(unsigned page=0;(int)page<=3;++page){
            (void)READ_DATA(f.source_block_sector+page,f.workspace+288);
            (void)READ_SPARE(f.source_block_sector+page,f.workspace+800);
            if(PROGRAM_SPARE(base+page,f.workspace+800)!=0)goto mark_primary_failure;
            if(PROGRAM_DATA(base+page,f.workspace+288)!=0)goto mark_primary_failure;
        }
        unsigned aligned=f.aligned_first;
        if(aligned>7&&COPY_BACK(base+4u,f.source_block_sector+4u,aligned-4u)!=0)goto mark_primary_failure;
    }else{
        f.workspace[1]=255;
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
    }
    compact=WW(0x23918d4u);
    f.workspace[1]=0;
    for(unsigned page=f.aligned_first;(int)page<(int)f.aligned_after;++page){
        if(!f.workspace[16u+page])continue;
        reset_ecc(&f);
        if(page!=f.first_offset&&PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
        if((int)page>=(int)f.first_offset&&(int)page<=(int)f.last_offset){
            if(PROGRAM_DATA(base+page,f.current_input)!=0)goto mark_primary_failure;
            f.current_input+=512u;
        }else{
            if(PROGRAM_DATA(base+page,compact)!=0)goto mark_primary_failure;
            compact+=512u;
        }
        if(page!=f.first_offset){snapshot_ecc(&f);if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;}
        else{save_ecc0(&f.saved_ecc0_largecopyback);save_ecc1(&f.saved_ecc1_largecopyback);}
    }
    unsigned aligned=f.aligned_after;
    if(aligned!=WW(0x2308bbcu)&&COPY_BACK(base+aligned,f.source_block_sector+aligned,256u-aligned)!=0)goto mark_primary_failure;
    f.workspace[1]=0;
    put_ecc1(&f,f.saved_ecc1_largecopyback);put_ecc0(&f,f.saved_ecc0_largecopyback);
    if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;

cleanup_original:
    if(f.rewrite_damage==0&&ERASE_BLOCK(f.old_or_allocated_block)==0&&CHECK_BLANK(f.old_or_allocated_block)==0){
        unsigned inverse=WW(0x23918d0u);
        WH(inverse+f.old_or_allocated_block*2u)=0xffffu;
    }else (void)native_fs_MarkRejectedPhysicalBlock(f.old_or_allocated_block);
    unsigned inverse=WW(0x23918d0u);
    WH(inverse+f.replacement_block*2u)=(unsigned short)f.encoded_parity;
    forward=WW(0x23918ccu);
    WH(forward+f.logical_block*2u)=(unsigned short)f.replacement_block;
    return 0;

mark_primary_failure:
    /* Original SP824 target: old block on replacement failure, allocated block
     * only on the initially-unmapped path. Do not invent rollback cleanup. */
    (void)native_fs_MarkRejectedPhysicalBlock(f.old_or_allocated_block);
    return -1;
}
