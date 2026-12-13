/* Full original2080EC2 policy: actual mapping, hardware ECC and real retries. */
#include "native_fs_physical_read.h"
#define PSREAD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define SRW(a) (*(volatile unsigned *)(a))
#define SRH(a) (*(volatile unsigned short *)(a))
#define SRB(a) (*(volatile unsigned char *)(a))
#define READ_SLOTS (*(volatile native_fs_physical_read_slots *)0x2308ba4u)

PSREAD_FN(native_fs_ReadPhysicalSector)
int native_fs_ReadPhysicalSector(unsigned logical_sector,unsigned output_address)
{
    unsigned shift=SRB(0x2308bc0u)&31u;
    unsigned block=logical_sector>>shift;
    unsigned map=SRW(0x23918ccu);
    unsigned physical=SRH(map+block*2u);
    if(!physical){
        unsigned destination=output_address;
        for(unsigned words=128;words;--words){SRW(destination)=0xffffffffu;destination+=4u;}
        return 0;
    }
    shift=SRB(0x2308bc0u)&31u;
    physical<<=shift;
    unsigned mask=SRW(0x2308bbcu)-1u;
    physical+=logical_sector&mask;
    struct {unsigned char spare[16];unsigned sector,retry;} volatile local;
    local.sector=physical;local.retry=0;
    for(;;){
        native_fs_physical_read_proc data=READ_SLOTS.read_data;
        if(data(local.sector,(unsigned char *)output_address)==-1)return -1;
        unsigned ecc0=SRB(0x300105u);
        ecc0|=(unsigned)SRB(0x300106u)<<8;
        ecc0|=(unsigned)SRB(0x300104u)<<16;
        unsigned ecc1=SRB(0x300108u);
        ecc1|=(unsigned)SRB(0x300109u)<<8;
        ecc1|=(unsigned)SRB(0x300107u)<<16;
        native_fs_physical_read_proc spare=READ_SLOTS.read_spare;
        if(spare(local.sector,(unsigned char *)local.spare)==-1)return -1;
        unsigned stored0=local.spare[13];
        stored0+=(unsigned)local.spare[14]<<8;
        stored0+=(unsigned)local.spare[15]<<16;
        unsigned stored1=local.spare[8];
        stored1+=(unsigned)local.spare[9]<<8;
        stored1+=(unsigned)local.spare[10]<<16;
        int first=0,second=0;
        if(stored0!=ecc0)first=native_fs_CorrectEcc256((unsigned char *)output_address,ecc0,stored0);
        if(stored1!=ecc1)second=native_fs_CorrectEcc256((unsigned char *)(output_address+256u),ecc1,stored1);
        if(first==0&&second==0)return 0;
        unsigned retry=local.retry+1u;
        local.retry=retry;
        if((int)retry>2)return -1;
    }
}
