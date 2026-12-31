/* SPDX-License-Identifier: Apache-2.0 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_resource_rom.h"
#include "native_hdc_font_state.h"
#include "native_gui_font_lifecycle.h"
unsigned native_dictionary_ClassifyTextPair(const unsigned char*);

FONT_FN(native_dictionary_CreateSongFont)
TextLogFont *native_dictionary_CreateSongFont(int dc,int size,unsigned weight)
{
    TextLogFont *font=native_gui_CreateLogFont(0,(const signed char*)BBK_DICT_TEXT_ROM(font_family),
        (const signed char*)BBK_DICT_TEXT_ROM(charset),(signed char)weight,'r','n','c','n','n',size,0);
    if(font && dc)native_gui_SelectFont(dc,font);
    return font;
}

FONT_FN(native_dictionary_MeasureBytes)
unsigned native_dictionary_MeasureBytes(const unsigned char *text,int size)
{
    unsigned remaining=size>0?(unsigned)size:native_runtime_strlen((unsigned)text);
    unsigned width=0;
    while(remaining){
        if(*text<128){
            unsigned font=BBK_LAST_HDC_FONT;
            if(font>=sizeof(native_app_rom_dictionary_speech.font_widths))break;
            width+=FONT_BYTE(BBK_DICT_SPEECH_ROM(font_widths)+font);
            ++text;--remaining;
        }else{
            /* A malformed trailing lead would underflow the original count. */
            if(remaining<2)break;
            unsigned shift=native_dictionary_ClassifyTextPair(text)&31;
            unsigned font=BBK_LAST_HDC_FONT;
            if(font>=sizeof(native_app_rom_dictionary_speech.font_widths))break;
            width+=FONT_BYTE(BBK_DICT_SPEECH_ROM(font_heights)+font)>>shift;
            text+=2;remaining-=2;
        }
    }
    return width;
}
