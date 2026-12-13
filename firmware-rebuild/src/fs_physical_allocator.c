/* Full original cursor allocation and rejection policies, no hardware stubs. */
#include "native_fs_physical_write.h"
#define FTL_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define AW(a) (*(volatile unsigned *)(a))
#define AH(a) (*(volatile unsigned short *)(a))
#define AB(a) (*(volatile unsigned char *)(a))
#define ASLOTS (*(volatile native_fs_ftl_slots *)0x2308b90u)
static __attribute__((always_inline)) inline void advance_cursor(unsigned cursor)
{
    unsigned next;
    if(AW(0x2308bd0u)==cursor)next=AH(0x2308bccu);
    else next=(unsigned)AH(0x2308bdcu)+1u;
    AH(0x2308bdcu)=(unsigned short)next;
}
FTL_FN(native_fs_FindFreePhysicalBlock)
unsigned native_fs_FindFreePhysicalBlock(unsigned old_block)
{
    unsigned start=AH(0x2308bdcu);
    native_fs_ftl_copyback_proc copy=ASLOTS.copy_back;
    if(copy&&old_block){
        unsigned plane=old_block&AW(0x2308bd4u);
        do{
            unsigned cursor=AH(0x2308bdcu);
            unsigned mask=AW(0x2308bd4u);
            if((cursor&mask)==plane){
                unsigned inverse=AW(0x23918d0u);
                if(AH(inverse+cursor*2u)==0xffffu){
                    native_fs_ftl_block_proc blank=ASLOTS.check_blank;
                    if(blank(cursor)==0){
                        unsigned found=AH(0x2308bdcu);
                        advance_cursor(found);
                        return found|0x80000000u;
                    }
                    cursor=AH(0x2308bdcu);
                    inverse=AW(0x23918d0u);
                    AH(inverse+cursor*2u)=0xffeeu;
                }
            }
            advance_cursor(AH(0x2308bdcu));
        }while(start!=(unsigned)AH(0x2308bdcu));
        start=AH(0x2308bdcu);
    }
    do{
        unsigned cursor=AH(0x2308bdcu);
        unsigned inverse=AW(0x23918d0u);
        if(AH(inverse+cursor*2u)==0xffffu){
            native_fs_ftl_block_proc blank=ASLOTS.check_blank;
            if(blank(cursor)==0){
                unsigned found=AH(0x2308bdcu);
                advance_cursor(found);
                return found;
            }
            cursor=AH(0x2308bdcu);
            inverse=AW(0x23918d0u);
            AH(inverse+cursor*2u)=0xffeeu;
        }
        advance_cursor(AH(0x2308bdcu));
    }while(start!=(unsigned)AH(0x2308bdcu));
    return 0xffffu;
}
FTL_FN(native_fs_MarkRejectedPhysicalBlock)
int native_fs_MarkRejectedPhysicalBlock(unsigned block)
{
    unsigned inverse=AW(0x23918d0u);
    AH(inverse+block*2u)=0xffeeu;
    unsigned char spare[16];
    (void)native_runtime_memset((unsigned)spare,0,16);
    unsigned shift=AB(0x2308bc0u)&31u;
    native_fs_ftl_program_proc program=ASLOTS.program_spare;
    return program(block<<shift,spare)==0?0:-1;
}
