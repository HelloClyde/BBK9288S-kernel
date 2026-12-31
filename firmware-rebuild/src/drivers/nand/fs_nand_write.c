/* Full original program/erase/copyback algorithms. Static draft only: no
 * hardware, timing, FTL session, live slots or whole-image validation claimed. */
#include "native_fs_nand_address.h"
#include "native_fs_physical_state.h"
#include "native_fs_nand_protocol.h"
#include "native_fs_nand_transfer.h"
#define NAND_FN(n) __attribute__((noinline,used,section(".c_" #n)))

static __attribute__((always_inline)) inline void finish_write(void)
{physical_atomic_set(FS_REG_ADDR(FS_NAND_SELECT),1);physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_WRITE);}
static __attribute__((always_inline)) inline void begin_write(void)
{physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_WRITE);physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);}
static __attribute__((always_inline)) inline void begin_addresses(void)
{physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);}
static __attribute__((always_inline)) inline void program_confirm(void)
{
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);FS_NAND_IO=FS_NAND_CMD_PROGRAM_CONFIRM;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
}
static __attribute__((always_inline)) inline int program_dma(const unsigned char *input)
{
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ECC.completion),0);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_ECC.active),0);
    unsigned saved_psr=physical_begin_nand_program();
    FS_DMA.length.word=0;
    FS_DMA.length.half=FS_NAND_SECTOR_BYTES;
    FS_DMA.length.split.mode=0x80;
    FS_DMA.source.word=(unsigned)input;
    unsigned mode=FS_DMA.source.split.mode&0x3fu;
    FS_DMA.source.split.mode=(unsigned char)mode;
    mode=FS_DMA.source.split.mode|0x30u; /* Required second actual MMIO read. */
    FS_DMA.source.split.mode=(unsigned char)mode;
    FS_DMA.destination.word=FS_REG_ADDR(FS_NAND_IO);
    mode=FS_DMA.destination.split.mode&0x0fu;
    FS_DMA.destination.split.mode=(unsigned char)mode;
    physical_atomic_set(FS_REG_ADDR(FS_DMA.destination.split.mode),6);
    unsigned remaining=fs_nand_launch_dma();
    physical_restore_psr(saved_psr);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_ECC.active),0);
    return remaining?0:-1;
}
static __attribute__((always_inline)) inline int wait_program_ecc(void)
{
    unsigned remaining=FS_NAND_ECC_POLLS;
    do{
        unsigned ready=FS_NAND_ECC.completion&1u;
        --remaining; /* Also decremented by the successful original JRNE.D. */
        if(ready)return 0;
    }while(remaining);
    return -1;
}

NAND_FN(native_fs_Nand0ProgramData)
int native_fs_Nand0ProgramData(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>FS_NAND0_BLOCK_SHIFT;
    if(block<=FS_NAND0_LAST_RESERVED_BLOCK)return -1;
    if(block>=native_fs_ActiveGeometry.block_limit)return -1;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_READ;
    FS_NAND_IO=FS_NAND_CMD_PROGRAM;
    begin_addresses();
    fs_nand0_sector(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    if(program_dma(input)==-1){finish_write();return -1;}
    program_confirm();
    if(native_fs_Nand0WaitReady(FS_NAND_PROGRAM_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&FS_NAND_STATUS_FAILED)return -1;
    return wait_program_ecc();
}
NAND_FN(native_fs_Nand1ProgramData)
int native_fs_Nand1ProgramData(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>FS_NAND1_BLOCK_SHIFT;
    if(block<=FS_NAND1_LAST_RESERVED_BLOCK)return -1;
    if(block>=native_fs_ActiveGeometry.block_limit)return -1;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_PROGRAM;
    begin_addresses();
    fs_nand1_data(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    if(program_dma(input)==-1){finish_write();return -1;}
    program_confirm();
    if(native_fs_Nand1WaitReady(FS_NAND_PROGRAM_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&FS_NAND_STATUS_FAILED)return -1;
    return wait_program_ecc();
}
NAND_FN(native_fs_Nand0ProgramSpare)
int native_fs_Nand0ProgramSpare(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>FS_NAND0_BLOCK_SHIFT;
    if(block<=FS_NAND0_LAST_RESERVED_BLOCK)return -1;
    if(block>=native_fs_ActiveGeometry.block_limit)return -1;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_READ_SPARE;
    FS_NAND_IO=FS_NAND_CMD_PROGRAM;
    begin_addresses();
    fs_nand0_sector(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    for(unsigned i=0;i<FS_NAND_SPARE_BYTES;++i){unsigned byte=input[i];FS_NAND_IO=(unsigned char)byte;}
    program_confirm();
    if(native_fs_Nand0WaitReady(FS_NAND_PROGRAM_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&FS_NAND_STATUS_FAILED)?-1:0;
}
NAND_FN(native_fs_Nand1ProgramSpare)
int native_fs_Nand1ProgramSpare(unsigned sector,const unsigned char *input)
{
    unsigned block=sector>>FS_NAND1_BLOCK_SHIFT;
    if(block<=FS_NAND1_LAST_RESERVED_BLOCK)return -1;
    if(block>=native_fs_ActiveGeometry.block_limit)return -1;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_PROGRAM;
    begin_addresses();
    fs_nand1_spare(sector);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    for(unsigned i=0;i<FS_NAND_SPARE_BYTES;++i){unsigned byte=input[i];FS_NAND_IO=(unsigned char)byte;}
    program_confirm();
    if(native_fs_Nand1WaitReady(FS_NAND_PROGRAM_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&FS_NAND_STATUS_FAILED)?-1:0;
}

NAND_FN(native_fs_Nand0EraseBlock)
int native_fs_Nand0EraseBlock(unsigned block)
{
    if(block<=FS_NAND0_LAST_RESERVED_BLOCK)return -1;
    if(block>=FS_SLOT(geometry).block_limit)return -1;
    if(native_fs_Nand0CheckBad(block)==-1)return -1;
    unsigned row=block<<FS_NAND0_BLOCK_SHIFT;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_ERASE;
    begin_addresses();
    fs_nand_row(row);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_ERASE_CONFIRM;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    if(native_fs_Nand0WaitReady(FS_NAND_ERASE_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    if(status&FS_NAND_STATUS_FAILED)return -1;
    FS_SLOT(family0_program)=1; /* Family0 only: original store2082238. */
    return 0;
}
NAND_FN(native_fs_Nand1EraseBlock)
int native_fs_Nand1EraseBlock(unsigned block)
{
    if(block<=FS_NAND1_LAST_RESERVED_BLOCK)return -1;
    if(block>=native_fs_ActiveGeometry.block_limit)return -1;
    if(native_fs_Nand1CheckBad(block)==-1)return -1;
    begin_write();
    FS_NAND_IO=FS_NAND_CMD_ERASE;
    begin_addresses();
    fs_nand_row(block<<FS_NAND1_ROW_SHIFT);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_ERASE_CONFIRM;
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
    if(native_fs_Nand1WaitReady(FS_NAND_ERASE_LIMIT)==-1){finish_write();return -1;}
    unsigned char status;
    if(native_fs_Nand1ReadStatus(&status)==-1){finish_write();return -1;}
    finish_write();
    return(status&FS_NAND_STATUS_FAILED)?-1:0; /* No family0 modification-word store here. */
}

NAND_FN(native_fs_Nand0CopyBack)
int native_fs_Nand0CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count)
{
    if((destination_sector>>FS_NAND0_BLOCK_SHIFT)<=FS_NAND0_LAST_RESERVED_BLOCK)return -1;
    if(count==0)return 0; /* Original R4 was reloaded with count before JP. */
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_WRITE);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);
    do{
        physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_READ;
        begin_addresses();
        fs_nand0_sector(source_sector);
        physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
        if(native_fs_Nand0WaitReady(FS_NAND_READ_LIMIT)==-1){finish_write();return -1;}
        physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_COPY_SMALL_PAGE;
        begin_addresses();
        fs_nand0_sector(destination_sector);
        physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
        program_confirm();
        if(native_fs_Nand0WaitReady(FS_NAND_PROGRAM_LIMIT)==-1){finish_write();return -1;}
        unsigned char status;
        if(native_fs_Nand0ReadStatus(&status)==-1){finish_write();return -1;}
        if(status&FS_NAND_STATUS_FAILED){finish_write();return -1;}
        ++source_sector;
        --count;
        ++destination_sector; /* Branch delay executes on final iteration too. */
    }while(count);
    finish_write();
    return 0;
}
NAND_FN(native_fs_Nand1CopyBack)
int native_fs_Nand1CopyBack(unsigned destination_sector,unsigned source_sector,unsigned count)
{
    unsigned source_page=source_sector>>FS_NAND1_PAGE_SHIFT;
    unsigned destination_page=destination_sector>>FS_NAND1_PAGE_SHIFT;
    physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_WRITE);
    physical_atomic_clear(FS_REG_ADDR(FS_NAND_SELECT),1);
    unsigned pages=count>>FS_NAND1_PAGE_SHIFT; /* Original truncates; no added bounds/alignment. */
    while(pages){
        physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_READ;
        begin_addresses();
        fs_nand1_page(source_page,0);
        physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
        physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_COPY_READ_CONFIRM;
        physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        int result=native_fs_Nand1WaitReady(FS_NAND_READ_LIMIT);
        if(result==-1){finish_write();return result;}
        physical_atomic_set(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_COPY_DESTINATION;
        begin_addresses();
        fs_nand1_page(destination_page,0);
        physical_atomic_clear(FS_REG_ADDR(FS_NAND_PORT.lines),FS_NAND_ADDRESS);
        program_confirm();
        result=native_fs_Nand1WaitReady(FS_NAND_PROGRAM_LIMIT);
        if(result==-1){finish_write();return result;}
        unsigned char status;
        result=native_fs_Nand1ReadStatus(&status);
        if(result==-1){finish_write();return result;}
        /* Original ignores status bit0 in this family. Do not invent a check. */
        ++destination_page;
        --pages;
        ++source_page;
    }
    finish_write();
    return 0;
}
