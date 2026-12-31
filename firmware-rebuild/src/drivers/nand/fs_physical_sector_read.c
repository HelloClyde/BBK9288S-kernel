/* Full original2080EC2 policy: actual mapping, hardware ECC and real retries. */
#include "native_fs_spare.h"
#include "native_fs_bus_registers.h"
#include "native_fs_physical_state.h"
#include "native_fs_block_maps.h"
#include "native_fs_physical_read.h"
#define PSREAD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define SRW(a) (*(volatile unsigned *)(a))

PSREAD_FN(native_fs_ReadPhysicalSector)
int native_fs_ReadPhysicalSector(unsigned logical_sector,unsigned output_address)
{
    unsigned shift=FS_SLOT(geometry).sector_shift_low&31u;
    unsigned block=logical_sector>>shift;
    native_fs_block_map map=(native_fs_block_map)native_boot_ram_storage.logical_map;
    unsigned physical=FS_MAP_ENTRY(map,block);
    if(!physical){
        unsigned destination=output_address;
        for(unsigned words=128;words;--words){SRW(destination)=0xffffffffu;destination+=4u;}
        return 0;
    }
    shift=FS_SLOT(geometry).sector_shift_low&31u;
    physical<<=shift;
    unsigned mask=FS_SLOT(geometry).sectors_per_block-1u;
    physical+=logical_sector&mask;
    struct {union {unsigned char spare[16];native_fs_spare record;};unsigned sector,retry;} volatile local;
    local.sector=physical;local.retry=0;
    for(;;){
        native_fs_physical_read_proc data=FS_SLOT(ops).read_data;
        if(data(local.sector,(unsigned char *)output_address)==-1)return -1;
        unsigned ecc0=FS_NAND_ECC.result[0].low;
        ecc0|=(unsigned)FS_NAND_ECC.result[0].middle<<8;
        ecc0|=(unsigned)FS_NAND_ECC.result[0].high<<16;
        unsigned ecc1=FS_NAND_ECC.result[1].low;
        ecc1|=(unsigned)FS_NAND_ECC.result[1].middle<<8;
        ecc1|=(unsigned)FS_NAND_ECC.result[1].high<<16;
        native_fs_physical_read_proc spare=FS_SLOT(ops).read_spare;
        if(spare(local.sector,(unsigned char *)local.spare)==-1)return -1;
        unsigned stored0=local.record.ecc0.low;
        stored0+=(unsigned)local.record.ecc0.middle<<8;
        stored0+=(unsigned)local.record.ecc0.high<<16;
        unsigned stored1=local.record.ecc1.low;
        stored1+=(unsigned)local.record.ecc1.middle<<8;
        stored1+=(unsigned)local.record.ecc1.high<<16;
        int first=0,second=0;
        if(stored0!=ecc0)first=native_fs_CorrectEcc256((unsigned char *)output_address,ecc0,stored0);
        if(stored1!=ecc1)second=native_fs_CorrectEcc256((unsigned char *)(output_address+256u),ecc1,stored1);
        if(first==0&&second==0)return 0;
        unsigned retry=local.retry+1u;
        local.retry=retry;
        if((int)retry>2)return -1;
    }
}
