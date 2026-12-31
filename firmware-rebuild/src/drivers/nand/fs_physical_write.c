/* Complete original WriteRange FTL policies. Protocol calls below remain real,
 * typed live-slot calls with explicit OPEN hardware suppliers, never stubs. */
#include "native_fs_bus_registers.h"
#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "native_fs_physical_write.h"
#define WRITE_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define WW(a) (*(volatile unsigned *)(a))
/* Each expression loads the actual callback before evaluating volatile frame
 * arguments, matching the original fresh target load. These are typed ordinary
 * C calls; no erased function prototype or native-address cast is used. */
#define READ_DATA(s,p) __extension__({native_fs_ftl_read_proc fn=FS_SLOT(ops).read_data;fn((s),(unsigned char *)(p));})
#define READ_SPARE(s,p) __extension__({native_fs_ftl_read_proc fn=FS_SLOT(ops).read_spare;fn((s),(unsigned char *)(p));})
#define PROGRAM_DATA(s,p) __extension__({native_fs_ftl_program_proc fn=FS_SLOT(ops).program_data;fn((s),(const unsigned char *)(p));})
#define PROGRAM_SPARE(s,p) __extension__({native_fs_ftl_program_proc fn=FS_SLOT(ops).program_spare;fn((s),(const unsigned char *)(p));})
#define COPY_BACK(d,s,n) __extension__({native_fs_ftl_copyback_proc fn=FS_SLOT(ops).copy_back;fn((d),(s),(n));})
#define ERASE_BLOCK(b) __extension__({native_fs_ftl_block_proc fn=FS_SLOT(ops).erase_block;fn((b));})
#define CHECK_BLANK(b) __extension__({native_fs_ftl_block_proc fn=FS_SLOT(ops).check_blank;fn((b));})

static __attribute__((always_inline)) inline void init_spare(volatile native_fs_write_frame *f)
{(void)native_runtime_memset((unsigned)f->workspace,255,sizeof(f->pages.active));}
static __attribute__((always_inline)) inline void write_parity(volatile native_fs_write_frame *f)
{
    unsigned parity=f->encoded_parity;
    f->pages.active.mirror.low=(unsigned char)parity;f->pages.active.mapping.low=(unsigned char)parity;
    f->pages.active.mirror.high=(unsigned char)(parity>>8);f->pages.active.mapping.high=(unsigned char)(parity>>8);
}
static __attribute__((always_inline)) inline void reset_ecc(volatile native_fs_write_frame *f)
{
    f->pages.active.ecc1.high=255;f->pages.active.ecc1.middle=255;f->pages.active.ecc1.low=255;
    f->pages.active.ecc0.high=255;f->pages.active.ecc0.middle=255;f->pages.active.ecc0.low=255;
}
static __attribute__((always_inline)) inline void snapshot_ecc(volatile native_fs_write_frame *f)
{
    f->pages.active.ecc1.low=FS_NAND_ECC.result[1].low;f->pages.active.ecc1.middle=FS_NAND_ECC.result[1].middle;f->pages.active.ecc1.high=FS_NAND_ECC.result[1].high;
    f->pages.active.ecc0.low=FS_NAND_ECC.result[0].low;f->pages.active.ecc0.middle=FS_NAND_ECC.result[0].middle;f->pages.active.ecc0.high=FS_NAND_ECC.result[0].high;
}
static __attribute__((always_inline)) inline void save_ecc0(volatile unsigned *field)
{
    *field=FS_NAND_ECC.result[0].low;
    unsigned middle=(unsigned)FS_NAND_ECC.result[0].middle<<8;
    unsigned value=*field|middle;
    value|=(unsigned)FS_NAND_ECC.result[0].high<<16;
    *field=value;
}
static __attribute__((always_inline)) inline void save_ecc1(volatile unsigned *field)
{
    *field=FS_NAND_ECC.result[1].low;
    unsigned middle=(unsigned)FS_NAND_ECC.result[1].middle<<8;
    unsigned value=*field|middle;
    value|=(unsigned)FS_NAND_ECC.result[1].high<<16;
    *field=value;
}
static __attribute__((always_inline)) inline unsigned sample_ecc1(void)
{
    unsigned value=FS_NAND_ECC.result[1].low;
    value|=(unsigned)FS_NAND_ECC.result[1].middle<<8;
    value|=(unsigned)FS_NAND_ECC.result[1].high<<16;
    return value;
}
static __attribute__((always_inline)) inline void put_ecc1(volatile native_fs_write_frame *f,unsigned value)
{f->pages.active.ecc1.low=(unsigned char)value;f->pages.active.ecc1.middle=(unsigned char)(value>>8);f->pages.active.ecc1.high=(unsigned char)(value>>16);}
static __attribute__((always_inline)) inline void put_ecc0(volatile native_fs_write_frame *f,unsigned value)
{f->pages.active.ecc0.low=(unsigned char)value;f->pages.active.ecc0.middle=(unsigned char)(value>>8);f->pages.active.ecc0.high=(unsigned char)(value>>16);}
static __attribute__((always_inline)) inline void clear_pending(volatile native_fs_write_frame *f)
{f->pages.active.mapping.high&=127;f->pages.active.mirror.high&=127;}

WRITE_FN(native_fs_WritePhysicalRange)
int native_fs_WritePhysicalRange(unsigned first,unsigned inclusive_last,unsigned input_address)
{
    volatile native_fs_write_frame f;
    f.input_start=input_address;
    unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
    f.logical_block=first>>shift;
    unsigned offset_mask=(unsigned)FS_SLOT(geometry).sectors_per_block_low-1u;
    f.first_offset=(unsigned short)(first&offset_mask);
    f.last_offset=(unsigned short)(inclusive_last&offset_mask);
    f.current_input=f.input_start;
    f.rewrite_damage=0;
    if(first>inclusive_last)return -1;
    unsigned count=inclusive_last-first+1u;
    if(count>FS_SLOT(geometry).sectors_per_block)return -1;
    native_fs_block_map forward=FS_FORWARD_MAP;
    f.old_or_allocated_block=FS_MAP_ENTRY(forward,f.logical_block);
    f.encoded_parity=(unsigned short)native_fs_EncodeBlockParity((unsigned short)f.logical_block);
    unsigned old=f.old_or_allocated_block;
    if(old==0){
        unsigned allocated=native_fs_FindFreePhysicalBlock(old);
        f.old_or_allocated_block=allocated;
        if(allocated==FS_ALLOCATION_FAILED)return -1;
        native_fs_block_map inverse=FS_REVERSE_MAP;
        FS_MAP_ENTRY(inverse,f.old_or_allocated_block)=(unsigned short)f.encoded_parity;
        forward=FS_FORWARD_MAP;
        FS_MAP_ENTRY(forward,f.logical_block)=(unsigned short)f.old_or_allocated_block;
        shift=FS_SLOT(geometry).sector_shift_low&31u;
        unsigned base=f.old_or_allocated_block<<shift;
        init_spare(&f);write_parity(&f);
        if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.pages.active.page_state=0;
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

    shift=FS_SLOT(geometry).sector_shift_low&31u;
    unsigned old_base=f.old_or_allocated_block<<shift;
    unsigned must_replace=0;
    for(unsigned page=f.first_offset;(int)page<=(int)f.last_offset;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.pages.active.page_state!=255){must_replace=1;break;}
    }
    if(!must_replace){
        init_spare(&f);f.pages.active.page_state=0;write_parity(&f);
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
    if(f.replacement_block==FS_ALLOCATION_FAILED)return -1;
    unsigned tagged=f.replacement_block&FS_COPYBACK_PLANE_TAG;
    if(!tagged){
        f.saved_ecc0_plain=FS_ERASED_ECC24;f.saved_ecc1_plain=FS_ERASED_ECC24;
        (void)native_runtime_memset((unsigned)(f.pages.page_mask),1,FS_SLOT(geometry).sectors_per_block);
        for(unsigned page=0;(int)page<(int)f.first_offset;++page){
            (void)READ_SPARE(old_base+page,f.workspace);
            if(f.pages.active.page_state!=255&&f.pages.active.byte2==255){
                unsigned scratch=FS_STORAGE_VIEW.scratch;
                (void)READ_DATA(old_base+page,scratch+page*512u);
            }else f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page]=0;
        }
        for(unsigned page=f.last_offset+1u;page<FS_SLOT(geometry).sectors_per_block;++page){
            (void)READ_SPARE(old_base+page,f.workspace);
            if(f.pages.active.page_state!=255&&f.pages.active.byte2==255){
                unsigned scratch=FS_STORAGE_VIEW.scratch;
                (void)READ_DATA(old_base+page,scratch+page*512u);
            }else f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page]=0;
        }
        init_spare(&f);f.pages.active.page_state=0;write_parity(&f);
        unsigned source=f.input_start;
        unsigned destination=FS_STORAGE_VIEW.scratch+f.first_offset*512u;
        unsigned words=(f.last_offset-f.first_offset+1u)<<7;
        while(words){unsigned value=WW(source);source+=4u;WW(destination)=value;destination+=4u;--words;}
        shift=FS_SLOT(geometry).sector_shift_low&31u;
        unsigned base=f.replacement_block<<shift;
        f.pages.active.mapping.high|=128;f.pages.active.mirror.high|=128;
        if(!f.pages.page_mask[0])f.pages.active.page_state=255;
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.pages.active.page_state=0;clear_pending(&f);
        for(unsigned page=0;page<FS_SLOT(geometry).sectors_per_block;++page){
            if(!f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page])continue;
            reset_ecc(&f);
            if(page&&PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;
            unsigned scratch=FS_STORAGE_VIEW.scratch;
            if(PROGRAM_DATA(base+page,scratch+page*512u)!=0)goto mark_primary_failure;
            if(page){snapshot_ecc(&f);if(PROGRAM_SPARE(base+page,f.workspace)!=0)goto mark_primary_failure;}
            else{save_ecc0(&f.saved_ecc0_plain);save_ecc1(&f.saved_ecc1_plain);}
        }
        f.pages.active.page_state=255;
        put_ecc1(&f,f.saved_ecc1_plain);put_ecc0(&f,f.saved_ecc0_plain);
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        goto cleanup_original;
    }

    f.replacement_block&=~FS_COPYBACK_PLANE_TAG;
    unsigned family=FS_SLOT(geometry).family;
    if(family==0){
        f.saved_ecc0_smallcopyback=FS_ERASED_ECC24;
        unsigned saved_second=FS_ERASED_ECC24;
        init_spare(&f);
        unsigned parity=f.encoded_parity;
        f.pages.active.mirror.low=(unsigned char)parity;f.pages.active.mapping.low=(unsigned char)parity;
        unsigned high=(parity>>8)|128u;
        f.source_block_sector=old_base;
        shift=FS_SLOT(geometry).sector_shift_low&31u;
        unsigned base=f.replacement_block<<shift;
        f.pages.active.mapping.high=(unsigned char)high;f.pages.active.mirror.high=(unsigned char)high;
        if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
        f.pages.active.page_state=FS_COPYBACK_PAGE;
        if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
        clear_pending(&f);
        if(f.first_offset){
            unsigned scratch=FS_STORAGE_VIEW.scratch;
            (void)READ_DATA(f.source_block_sector,scratch);
            (void)READ_SPARE(f.source_block_sector,f.pages.first_spare.raw);
            if(PROGRAM_SPARE(base,f.pages.first_spare.raw)!=0)goto mark_primary_failure;
            scratch=FS_STORAGE_VIEW.scratch;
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
        f.pages.active.page_state=0;
        put_ecc1(&f,saved_second);put_ecc0(&f,f.saved_ecc0_smallcopyback);
        if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
        goto cleanup_original;
    }

    f.saved_ecc0_largecopyback=FS_ERASED_ECC24;f.saved_ecc1_largecopyback=FS_ERASED_ECC24;
    f.aligned_first=0;f.aligned_after=256;
    unsigned first_page=f.first_offset;
    if(first_page>3)f.aligned_first=first_page&0xfffcu;
    unsigned last_page=f.last_offset;
    if(last_page<=251)f.aligned_after=(unsigned short)((last_page&0xfffcu)+4u);
    (void)native_runtime_memset((unsigned)(f.pages.page_mask),1,sizeof(f.pages.page_mask));
    unsigned compact=FS_STORAGE_VIEW.scratch;
    for(unsigned page=f.aligned_first;(int)page<(int)f.first_offset;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.pages.active.page_state!=255){(void)READ_DATA(old_base+page,compact);compact+=512u;}
        else f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page]=0;
    }
    for(unsigned page=f.last_offset+1u;(int)page<(int)f.aligned_after;++page){
        (void)READ_SPARE(old_base+page,f.workspace);
        if(f.pages.active.page_state!=255){(void)READ_DATA(old_base+page,compact);compact+=512u;}
        else f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page]=0;
    }
    init_spare(&f);
    unsigned parity=f.encoded_parity;
    f.pages.active.mirror.low=(unsigned char)parity;f.pages.active.mapping.low=(unsigned char)parity;
    unsigned high=(parity>>8)|128u;
    f.source_block_sector=old_base;
    shift=FS_SLOT(geometry).sector_shift_low&31u;
    unsigned base=f.replacement_block<<shift;
    f.pages.active.mapping.high=(unsigned char)high;f.pages.active.mirror.high=(unsigned char)high;
    if(f.first_offset&&PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
    f.pages.active.page_state=FS_COPYBACK_PAGE;
    if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;
    clear_pending(&f);
    if(f.aligned_first){
        for(unsigned page=0;(int)page<=3;++page){
            (void)READ_DATA(f.source_block_sector+page,f.pages.sector);
            (void)READ_SPARE(f.source_block_sector+page,f.pages.copy_spare.raw);
            if(PROGRAM_SPARE(base+page,f.pages.copy_spare.raw)!=0)goto mark_primary_failure;
            if(PROGRAM_DATA(base+page,f.pages.sector)!=0)goto mark_primary_failure;
        }
        unsigned aligned=f.aligned_first;
        if(aligned>7&&COPY_BACK(base+4u,f.source_block_sector+4u,aligned-4u)!=0)goto mark_primary_failure;
    }else{
        f.pages.active.page_state=255;
        if(PROGRAM_SPARE(base,f.workspace)!=0)goto mark_primary_failure;
    }
    compact=FS_STORAGE_VIEW.scratch;
    f.pages.active.page_state=0;
    for(unsigned page=f.aligned_first;(int)page<(int)f.aligned_after;++page){
        if(!f.workspace[__builtin_offsetof(native_fs_page_scratch,page_mask)+page])continue;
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
    if(aligned!=FS_SLOT(geometry).sectors_per_block&&COPY_BACK(base+aligned,f.source_block_sector+aligned,256u-aligned)!=0)goto mark_primary_failure;
    f.pages.active.page_state=0;
    put_ecc1(&f,f.saved_ecc1_largecopyback);put_ecc0(&f,f.saved_ecc0_largecopyback);
    if(PROGRAM_SPARE(base+f.first_offset,f.workspace)!=0)goto mark_primary_failure;

cleanup_original:
    if(f.rewrite_damage==0&&ERASE_BLOCK(f.old_or_allocated_block)==0&&CHECK_BLANK(f.old_or_allocated_block)==0){
        native_fs_block_map inverse=FS_REVERSE_MAP;
        FS_MAP_ENTRY(inverse,f.old_or_allocated_block)=FS_BLOCK_FREE;
    }else (void)native_fs_MarkRejectedPhysicalBlock(f.old_or_allocated_block);
    native_fs_block_map inverse=FS_REVERSE_MAP;
    FS_MAP_ENTRY(inverse,f.replacement_block)=(unsigned short)f.encoded_parity;
    forward=FS_FORWARD_MAP;
    FS_MAP_ENTRY(forward,f.logical_block)=(unsigned short)f.replacement_block;
    return 0;

mark_primary_failure:
    /* Original SP824 target: old block on replacement failure, allocated block
     * only on the initially-unmapped path. Do not invent rollback cleanup. */
    (void)native_fs_MarkRejectedPhysicalBlock(f.old_or_allocated_block);
    return -1;
}
