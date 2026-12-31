/* SPDX-License-Identifier: Apache-2.0 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_query_ram.h"
#include "native_dictionary_decoder_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_configure.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_services.h"
int native_dictionary_SearchWord(const char*);
unsigned native_dictionary_PronunciationIndex(unsigned);
#define H(at) (*(volatile unsigned short*)(at))
#define W(at) DICT_WORD(at)
#define B(at) DICT_BYTE(at)
#define RECORD ((native_dictionary_source_record *)BBK_DICT_ACTIVE_RECORD)

DICT_FN(native_dictionary_DecodeSymbol)
unsigned native_dictionary_DecodeSymbol(void)
{
    DICT_LOOKUP.node=512;
    unsigned symbol;
    do {
        unsigned bit=(unsigned char)native_dictionary_ReadTextBit();
        unsigned node=DICT_LOOKUP.node;
        unsigned branch=bit?DICT_BRANCHES.one:DICT_BRANCHES.zero;
        DICT_LOOKUP.node=H(branch+2u*(node-512u));
        symbol=DICT_LOOKUP.node;
    }while(symbol>511);
    return symbol;
}

DICT_FN(native_dictionary_ReadSetting)
unsigned native_dictionary_ReadSetting(unsigned raw_index,unsigned char *values)
{
    unsigned index=(unsigned char)raw_index;
    struct u_FAT_FILE *file=native_fs_fopen((const char*)BBK_DICT_ERRORS_ROM(settings_path),(const char*)BBK_DICT_ERRORS_ROM(read_mode));
    if(!file)return 255;
    native_fs_fseek(file,0,0);
    native_fs_fread(values,1,4,file);
    native_fs_fclose(file);
    /* The on-disk record only supplies four bytes. */
    return index<4?values[index]:255;
}

#define INDEX_FILE ((struct u_FAT_FILE*)W(BBK_DICT_NAV_ADDR(ui.config_file)))
DICT_FN(native_dictionary_HasPronunciation)
int native_dictionary_HasPronunciation(unsigned raw_kind,unsigned entry)
{
    unsigned char bytes[5],word[5];
    unsigned kind=(unsigned char)raw_kind;
    native_runtime_memset((unsigned)bytes,0,5);
    native_runtime_memset((unsigned)word,0,5);
    if(!INDEX_FILE||native_dictionary_PronunciationIndex(kind)==~0u)return -1;
    unsigned offset=native_dictionary_PronunciationIndex(kind)+3u*entry;
    native_fs_fseek(INDEX_FILE,(long)offset,0);
    native_fs_fread(bytes,3,1,INDEX_FILE);
    word[0]=bytes[0];word[1]=bytes[1];word[2]=bytes[2];word[3]=0;
    unsigned packed=word[0]|((unsigned)word[1]<<8)|((unsigned)word[2]<<16);
    return packed==0xffffffu?-1:1;
}

static const char *source_name(unsigned kind)
{
    return (const char*)W(BBK_DICT_CATALOG_ADDR(source_paths)+4u*kind);
}

/* Unlike FindCollectionRow, this entry never updates the viewer paths. */
DICT_FN(native_dictionary_SearchSource)
int native_dictionary_SearchSource(unsigned raw_kind,const char *query)
{
    unsigned kind=(unsigned char)raw_kind;
    if(kind>9)return -1;
    int result=-1;
    if((unsigned char)native_dictionary_LoadConfiguration(source_name(kind),RECORD,0)){
        native_dictionary_ActivateSource(RECORD);
        result=native_dictionary_SearchWord(query);
        native_dictionary_ReleaseView();
    }
    native_dictionary_ReleaseBuffers();
    return result;
}

static int read_source(unsigned kind,int row,unsigned char *out,unsigned detail)
{
    native_dictionary_LoadConfiguration(source_name(kind),RECORD,detail);
    native_dictionary_ActivateSource(RECORD);
    int valid=row<=(int)W(BBK_DICT_RECORD_FIELD(word24));
    if(valid)native_dictionary_ReadText(row,out,detail?0x5000:120,1);
    native_dictionary_ReleaseView();
    native_dictionary_ReleaseBuffers();
    return valid;
}

DICT_FN(native_dictionary_ReadSourceHeading)
int native_dictionary_ReadSourceHeading(unsigned raw_kind,int row,unsigned char *out)
{
    unsigned kind=(unsigned char)raw_kind;
    native_runtime_memset((unsigned)out,0,120);
    if(kind>9||native_fs_access(source_name(kind),0)==-1)return 0;
    return read_source(kind,row,out,0);
}

DICT_FN(native_dictionary_ReadSourceDetail)
int native_dictionary_ReadSourceDetail(unsigned raw_kind,int row,unsigned char *out)
{
    unsigned kind=(unsigned char)raw_kind;
    if(kind>9)return 0;
    return read_source(kind,row,out,1);
}

DICT_FN(native_dictionary_ActiveSubsource)
unsigned native_dictionary_ActiveSubsource(void)
{
    return B(BBK_DICT_ACTIVE_SUBSOURCE);
}

DICT_FN(native_dictionary_SourceLanguage)
unsigned native_dictionary_SourceLanguage(void)
{
    return B(BBK_DICT_VIEW_ADDR(language));
}

DICT_FN(native_dictionary_SwapSourceHalves)
int native_dictionary_SwapSourceHalves(volatile unsigned *value)
{
    typedef unsigned short half __attribute__((may_alias));
    volatile half *halves=(volatile half*)value;
    unsigned high=halves[0],low=halves[1];
    *value=(high<<16)|low;
    return 1;
}

DICT_FN(native_dictionary_FillRowMarker)
int native_dictionary_FillRowMarker(volatile unsigned char *text,unsigned code)
{
    for(unsigned i=0;i<10;++i)text[i]=(unsigned char)(code+'a');
    text[9]=0;
    return 0;
}
