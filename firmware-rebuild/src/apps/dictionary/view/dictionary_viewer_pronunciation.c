/* SPDX-License-Identifier: Apache-2.0
 * 9288S dictionary sound-index lookup and per-word playback.
 * The caller owns the index, the player reopens the audio data separately.
 * Original malformed-index, short-read and allocation-failure behavior is
 * preserved. The 2,000-byte buffer requires a valid pair of offsets.
 */
#include "native_gui_text_calls.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_resource_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_services.h"
#include "native_gui_frames.h"
#include "native_gui_image_area.h"
int native_gui_power_CheckBattery(void);
int native_dictionary_PlayCompressedWord(const unsigned char *,unsigned);

#define B(a) DICT_BYTE(a)
#define W(a) DICT_WORD(a)
#define FILE_AT(a) (*(struct u_FAT_FILE *volatile *)(a))
enum { INDEX=BBK_DICT_NAV_ADDR(ui.config_file), BANK=BBK_DICT_VOICE_RAM(bank_file), STATUS=BBK_DICT_VOICE_RAM(status), BANK_BASE=BBK_DICT_VOICE_RAM(bank_base),
       PLAYED=BBK_DICT_VOICE_RAM(played), BUFFER=BBK_DICT_HANDLES(pronunciation_buffer), NO_WORD=0xffffff };
static inline void notice(unsigned text,unsigned title)
{
    native_gui_MessageBox(0,(const signed char *)text,(const signed char *)title,0x100000);
}

DICT_FN(native_dictionary_PronunciationIndex)
unsigned native_dictionary_PronunciationIndex(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    return kind<=9 ? W(BBK_DICT_VOICE_INDEX(kind)) : ~0u;
}

static inline void read_bank(long offset,unsigned count)
{
    native_fs_fseek(FILE_AT(BANK),offset,0);
    unsigned dest=W(BUFFER);
    native_fs_fread((void *)dest,1,count,FILE_AT(BANK));
}

DICT_FN(native_dictionary_ReadPronunciation)
int native_dictionary_ReadPronunciation(unsigned entry)
{
    struct u_FAT_FILE *file=FILE_AT(BANK);
    native_fs_fseek(file,(long)W(BANK_BASE),0);
    unsigned buffer=W(BUFFER);
    native_fs_fread((void *)buffer,1,4,FILE_AT(BANK));
    unsigned base=W(W(BUFFER));
    base+=W(BANK_BASE);
    if(entry==NO_WORD){
        B(STATUS)=255;
        return -1;
    }
    read_bank((long)(4u*entry+4u),8);
    buffer=W(BUFFER);
    unsigned start=W(buffer);
    unsigned length=W(buffer+4)-start;
    read_bank((long)(base+start),length);
    if(B(BBK_DICT_MENU_ADDR(show_pronunciation))){
        if(!native_gui_power_CheckBattery())return 0;
        native_gui_SetInstantPaint(1);
        unsigned background=native_gui_GetSysPixelIndex(15);
        native_dictionary_FillBackground((int)DICT_DC,20,100,104,30,background);
        native_gui_Rectangle((int)DICT_DC,20,100,124,130);
        native_gui_TextOutLen((int)DICT_DC,42,109,(const signed char *)BBK_DICT_SPEECH_ROM(playing),-1);
        native_gui_PutImageArea((int)DICT_DC,25,110,12,12,(unsigned char *)BBK_DICT_MARKER_ADDR);
        native_gui_SetInstantPaint(0);
    }
    int result=native_dictionary_PlayCompressedWord((const unsigned char *)W(BUFFER),length);
    B(PLAYED)=(unsigned char)result;
    return result;
}

DICT_FN(native_dictionary_RunPronunciation)
void native_dictionary_RunPronunciation(unsigned entry)
{
    unsigned buffer=native_runtime_malloc(2000);
    W(BUFFER)=buffer;
    if(!buffer)notice(BBK_DICT_SPEECH_ROM(memory_error),BBK_DICT_SPEECH_ROM(title));
    native_dictionary_ReadPronunciation(entry);
    native_runtime_free(W(BUFFER));
}

DICT_FN(native_dictionary_PlayBankEntry)
int native_dictionary_PlayBankEntry(unsigned kind,unsigned entry)
{
    (void)kind;
    B(STATUS)=1;
    B(PLAYED)=0;
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_DICT_SPEECH_ROM(bank_path),(const char *)BBK_DICT_SPEECH_ROM(read_mode));
    FILE_AT(BANK)=file;
    if(!file){notice(BBK_DICT_SPEECH_ROM(open_error),BBK_DICT_SPEECH_ROM(title));return -1;}
    W(BANK_BASE)=0;
    native_dictionary_RunPronunciation(entry);
    native_fs_fclose(FILE_AT(BANK));
    return B(PLAYED) ? (signed char)B(STATUS) : 0;
}

DICT_FN(native_dictionary_PlayPronunciation)
int native_dictionary_PlayPronunciation(unsigned raw_kind,unsigned row)
{
    unsigned kind=(unsigned char)raw_kind;
    unsigned char index[8],decoded[8];
    native_runtime_memset((unsigned)index,0,5);
    native_runtime_memset((unsigned)decoded,0,5);
    if(!FILE_AT(INDEX)){notice(BBK_DICT_ERRORS_ROM(index_missing),BBK_DICT_CONFIG_ROM(prompt_title));return -1;}
    struct u_FAT_FILE *probe=native_fs_fopen((const char *)BBK_DICT_ERRORS_ROM(bank_path),(const char *)BBK_DICT_ERRORS_ROM(read_mode));
    if(!probe){notice(BBK_DICT_ERRORS_ROM(bank_missing),BBK_DICT_CONFIG_ROM(prompt_title));return -1;}
    if(native_dictionary_PronunciationIndex(kind)!=~0u){
        unsigned pos=native_dictionary_PronunciationIndex(kind)+3u*row;
        native_fs_fseek(FILE_AT(INDEX),(long)pos,0);
        native_fs_fread(index,3,1,FILE_AT(INDEX));
        decoded[0]=index[0];decoded[1]=index[1];decoded[2]=index[2];decoded[3]=0;
        unsigned entry=decoded[0]|((unsigned)decoded[1]<<8)|((unsigned)decoded[2]<<16);
        if(entry!=NO_WORD){
            int answer=native_dictionary_PlayBankEntry(kind,entry);
            native_fs_fclose(probe);
            return answer;
        }
    }
    notice(BBK_DICT_ERRORS_ROM(no_pronunciation),BBK_DICT_CONFIG_ROM(prompt_title));
    native_fs_fclose(probe);
    return -1;
}
