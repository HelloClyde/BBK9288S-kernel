/* SPDX-License-Identifier: Apache-2.0 - ordinary C draft, not selected/accepted.
 * Original204CBEE ends at204CED2. CF24 is a separate access wrapper.
 * All numeric addresses below denote existing ordinary data or strings.
 */
#include "native_file_panel_rom.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_external_source.h"
#include "fs_mutation_abi.h"
#include "fs_read_abi.h"
#define SOURCE_SHORT(a) (*(volatile short *)(unsigned)(a))

/* Original local48 layout, including the word-sized truncated mode. Keep the
 * 32-byte raw signature copy adjacent to those original fields; no blanket
 * initialization or automatic NUL termination is added. The original strcmp
 * may escape this object for unterminated malformed signatures: static only.
 */
typedef struct {
    unsigned char signature[32];
    unsigned mode;
    struct u_FAT_FILE *stream;
    unsigned secondary_displacement;
    native_addr32 allocation;
} native_dictionary_external_frame;
_Static_assert(sizeof(native_dictionary_external_frame)==48 &&
    offsetof(native_dictionary_external_frame,mode)==32 &&
    offsetof(native_dictionary_external_frame,stream)==36 &&
    offsetof(native_dictionary_external_frame,secondary_displacement)==40 &&
    offsetof(native_dictionary_external_frame,allocation)==44,"original external local48 fields");

DICT_FN(native_dictionary_SwapSourceBE16)
int native_dictionary_SwapSourceBE16(volatile unsigned char *bytes)
{
    unsigned first=bytes[0];
    unsigned second=bytes[1];
    *(volatile unsigned short *)bytes=(unsigned short)((first<<8)|second);
    return 1;
}

DICT_FN(native_dictionary_ReadSourceBE32)
unsigned native_dictionary_ReadSourceBE32(const volatile unsigned char *bytes)
{
    unsigned first=bytes[0];
    unsigned second=bytes[1];
    unsigned third=bytes[2];
    unsigned fourth=bytes[3];
    return (first<<24)+(second<<16)+(third<<8)+fourth;
}

DICT_FN(native_dictionary_ReadSourceBE16)
unsigned short native_dictionary_ReadSourceBE16(const volatile unsigned char *bytes)
{
    unsigned first=bytes[0];
    unsigned second=bytes[1];
    return (unsigned short)((first<<8)+second);
}

DICT_FN(native_dictionary_OpenExternalSource)
int native_dictionary_OpenExternalSource(const char *name,unsigned char mode)
{
    volatile native_dictionary_external_frame frame;
    frame.mode=mode;
    native_addr32 buffer=native_runtime_malloc(0x2000);
    if(!buffer)return -1;
    frame.allocation=buffer;
    frame.stream=native_fs_fopen(name,(const char *)BBK_DICT_WINDOW_ROM(read_mode));
    if(!frame.stream)return -1; /* Original allocation leak is preserved. */
    (void)native_fs_fseek(frame.stream,(long)DICT_WORD(BBK_DICT_ROWS_ADDR(source_offset)),0);
    (void)native_fs_fread((void *)buffer,1,64,frame.stream);
    (void)native_runtime_memcpy((unsigned)frame.signature,buffer+6u,32);
    (void)native_fs_fread((void *)buffer,1,0x2000,frame.stream);
    (void)native_runtime_memcpy(BBK_DICT_EXTERNAL(signature),buffer+0x1001u,32);
    if(native_runtime_strcmp((unsigned)frame.signature,BBK_DICT_EXTERNAL(signature))!=0)
        return -1; /* Original allocation and stream leak are preserved. */

    (void)native_runtime_strcpy(BBK_DICT_NAMES_RAM(external_path),(unsigned)name);
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].file_name))=BBK_DICT_NAMES_RAM(external_path);
    DICT_WORD(BBK_DICT_EXTERNAL(records[1].file_name))=BBK_DICT_NAMES_RAM(external_path);
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].word0))=DICT_WORD(BBK_DICT_ROWS_ADDR(source_offset))+0x2000u;
    unsigned decoded=native_dictionary_ReadSourceBE32((const volatile unsigned char *)buffer);
    unsigned origin=DICT_WORD(BBK_DICT_ROWS_ADDR(source_offset));
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].word4))=decoded+origin+0x2000u;
    frame.secondary_displacement=native_dictionary_ReadSourceBE32((const volatile unsigned char *)(buffer+4u));
    unsigned short length=native_dictionary_ReadSourceBE16((const volatile unsigned char *)(buffer+8u));
    SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_a_raw))=(short)length;
    SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_b_raw))=(short)length;
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].word24))=(unsigned short)native_dictionary_ReadSourceBE32((const volatile unsigned char *)(buffer+10u));
    (void)native_runtime_memcpy(BBK_DICT_EXTERNAL(index[0][0]),buffer+14u,(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_a_raw)));
    (void)native_runtime_memcpy(BBK_DICT_EXTERNAL(index[0][1]),buffer+14u+(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_a_raw)),(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_b_raw)));
    for(unsigned short index=0;(int)index<(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[0].count_a_raw))/2;index=(unsigned short)(index+1u)){
        unsigned displacement=(unsigned)index*2u;
        (void)native_dictionary_SwapSourceBE16((volatile unsigned char *)(BBK_DICT_EXTERNAL(index[0][0])+displacement));
        (void)native_dictionary_SwapSourceBE16((volatile unsigned char *)(BBK_DICT_EXTERNAL(index[0][1])+displacement));
    }
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].table_a))=BBK_DICT_EXTERNAL(index[0][0]);
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].table_b))=BBK_DICT_EXTERNAL(index[0][1]);
    DICT_WORD(BBK_DICT_EXTERNAL(records[0].word32))=DICT_WORD(BBK_DICT_ROWS_ADDR(source_offset))+0x1540u;
    (void)native_runtime_strcpy(DICT_WORD(BBK_DICT_EXTERNAL(records[0].file_name)),(unsigned)name);
    DICT_BYTE(BBK_DICT_VIEW_ADDR(language))=*(const volatile unsigned char *)(buffer+0x1000u);
    DICT_WORD(BBK_DICT_EXTERNAL(capacity))=native_dictionary_ReadSourceBE32((const volatile unsigned char *)(buffer+0x1040u));

    if(frame.mode){
        buffer+=0x800u;
        DICT_WORD(BBK_DICT_EXTERNAL(records[1].word0))=DICT_WORD(BBK_DICT_EXTERNAL(records[0].word4))+frame.secondary_displacement;
        decoded=native_dictionary_ReadSourceBE32((const volatile unsigned char *)buffer);
        origin=DICT_WORD(BBK_DICT_EXTERNAL(records[1].word0));
        DICT_WORD(BBK_DICT_EXTERNAL(records[1].word4))=decoded+origin;
        length=native_dictionary_ReadSourceBE16((const volatile unsigned char *)(buffer+8u));
        SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_a_raw))=(short)length;
        SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_b_raw))=(short)length;
        DICT_WORD(BBK_DICT_EXTERNAL(records[1].word24))=DICT_WORD(BBK_DICT_EXTERNAL(records[0].word24));
        (void)native_runtime_memcpy(BBK_DICT_EXTERNAL(index[1][0]),buffer+14u,(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_a_raw)));
        (void)native_runtime_memcpy(BBK_DICT_EXTERNAL(index[1][1]),buffer+14u+(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_a_raw)),(unsigned)(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_b_raw)));
        for(unsigned short index=0;(int)index<(int)SOURCE_SHORT(BBK_DICT_EXTERNAL(records[1].count_a_raw))/2;index=(unsigned short)(index+1u)){
            unsigned displacement=(unsigned)index*2u;
            (void)native_dictionary_SwapSourceBE16((volatile unsigned char *)(BBK_DICT_EXTERNAL(index[1][0])+displacement));
            (void)native_dictionary_SwapSourceBE16((volatile unsigned char *)(BBK_DICT_EXTERNAL(index[1][1])+displacement));
        }
        DICT_WORD(BBK_DICT_EXTERNAL(records[1].table_a))=BBK_DICT_EXTERNAL(index[1][0]);
        DICT_WORD(BBK_DICT_EXTERNAL(records[1].table_b))=BBK_DICT_EXTERNAL(index[1][1]);
    }
    native_runtime_free(frame.allocation);
    (void)native_fs_fclose(frame.stream);
    return 1;
}
