/* SPDX-License-Identifier: Apache-2.0 */
/* Complete small ordinary suppliers, including both distinct parser returns.
 * Their unbounded original input/short-read/failure domains remain OPEN. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_key_list.h"
unsigned native_dictionary_ConfigureSource(const char *,unsigned,unsigned);
const char *native_dictionary_SourceName(unsigned);
int native_gui_font_Strtol(const signed char *,signed char **,int);
#define VIEWER_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define W(a) (*(volatile unsigned *)(a))
#define H(a) (*(volatile unsigned short *)(a))
#define B(a) (*(volatile unsigned char *)(a))

VIEWER_FN(native_dictionary_ReadPrimaryText)
int native_dictionary_ReadPrimaryText(unsigned unused_kind,const char *unused_path,unsigned row,unsigned char *output)
{
    (void)unused_kind;(void)unused_path;
    (void)native_dictionary_ConfigureSource((const char *)BBK_DICT_VIEW_ADDR(current_path),B(BBK_DICT_VIEW_ADDR(kind)),0);
    (void)native_runtime_memset(BBK_DICT_LINE_ADDR,0,BBK_DICT_LINE_BYTES);
    (void)native_dictionary_ReadText((int)row,(unsigned char *)BBK_DICT_LINE_ADDR,BBK_DICT_LINE_BYTES,1);
    unsigned cursor=(unsigned)output;B(cursor++)=9;
    (void)native_dictionary_FormatListText((unsigned char *)cursor,(const unsigned char *)BBK_DICT_LINE_ADDR);
    cursor+=native_runtime_strlen(cursor);B(cursor)=9;B(cursor+1u)=13;cursor+=2;
    (void)native_dictionary_ConfigureSource((const char *)BBK_DICT_VIEW_ADDR(current_path),B(BBK_DICT_VIEW_ADDR(kind)),1);
    (void)native_dictionary_ReadText((int)row,(unsigned char *)cursor,0x5000,1);
    unsigned value=B(cursor);
    if(!value)return (int)native_runtime_memcpy(cursor,BBK_DICT_ERRORS_ROM(no_english),19);
    return (int)value;
}

VIEWER_FN(native_dictionary_FormatViewerCaption)
int native_dictionary_FormatViewerCaption(unsigned unused_row,unsigned raw_category)
{
    (void)unused_row;
    char caption[52];unsigned category=(unsigned char)raw_category;
    (void)native_runtime_memset((unsigned)caption,0,50);
    (void)native_runtime_memcpy((unsigned)caption,(unsigned)native_dictionary_SourceName(B(BBK_DICT_VIEW_ADDR(kind))),8);
    unsigned length=native_runtime_strlen((unsigned)caption);
    (void)native_runtime_strcpy((unsigned)caption+length,W(BBK_DICT_CATALOG_ADDR(captions)+4u*category));
    H(BBK_DICT_PAGE(height))=(unsigned short)(H(BBK_SCREEN_HEIGHT_ADDR)-H(BBK_DICT_PAGE(top)));
    (void)native_runtime_memset(BBK_DICT_PAGE(caption),0,20);
    length=native_runtime_strlen((unsigned)caption);
    return (int)native_runtime_memcpy(BBK_DICT_PAGE(caption),(unsigned)caption,length);
}

VIEWER_FN(native_dictionary_ParseDecimal)
int native_dictionary_ParseDecimal(const signed char *text)
{
    return native_gui_font_Strtol(text,0,10);
}

static __attribute__((noinline)) int collect_rows(unsigned *rows,unsigned row)
{
    char digits[6];unsigned digit_count=0;
    int position=0,count=0;
    (void)native_runtime_memset((unsigned)digits,0,6);
    unsigned buffer=native_runtime_malloc(2000);
    if(!buffer)(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(temp_error));
    (void)native_runtime_memset(buffer,0,2000);
    (void)native_dictionary_ReadText((int)row,(unsigned char *)buffer,2000,1);
    if(B(buffer)!=0){
        do{
            if(B(buffer+(unsigned)position)==44u){
                B((unsigned)digits+digit_count)=0;
                int value=native_dictionary_ParseDecimal((const signed char *)digits);
                digit_count=0;rows[count]=(unsigned)value;count=(short)((unsigned)count+1u);
                position=(short)((unsigned)position+1u);
            }
            /* Comma path deliberately consumes the following byte here in
             * the SAME iteration, even if it is NUL. No trailing flush. */
            unsigned previous=digit_count;digit_count=(unsigned char)(digit_count+1u);
            int old_position=position;position=(short)((unsigned)position+1u);
            B((unsigned)digits+previous)=B(buffer+(unsigned)old_position);
        }while(B(buffer+(unsigned)position)!=0);
    }
    native_runtime_free(buffer);return count;
}
VIEWER_FN(native_dictionary_CollectRelatedRows)
int native_dictionary_CollectRelatedRows(unsigned *rows,unsigned row)
{
    return collect_rows(rows,row);
}
VIEWER_FN(native_dictionary_CollectAlternativeRows)
int native_dictionary_CollectAlternativeRows(unsigned *rows,unsigned row)
{
    (void)collect_rows(rows,row);
    /* Original9AFE EXT4 loads signed halfword at output+4. It returns the
     * low signed half of SECOND parsed item, not number of parsed rows. */
    return *(volatile short *)((unsigned)rows+4u);
}
