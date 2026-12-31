/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_text_font.h"

static int mapped(volatile DC *dc,int value,unsigned axis)
{
    unsigned n=((u32)value-D32(dc,BBK_DC_AT(logical_x)+axis))*D32(dc,BBK_DC_AT(viewport_width)+axis);
    unsigned q=native_runtime_map_divide(n,D32(dc,BBK_DC_AT(logical_width)+axis));
    q+=D32(dc,BBK_DC_AT(bounds.left)+axis);
    return (int)(q+D32(dc,BBK_DC_AT(viewport_x)+axis));
}

/* Factory 02039230 performs coordinate conversion and bitmap lookups but
 * never copies glyphs to the display. Coordinates are local scratch only. */
TEXT_FN(native_gui_text_PreloadGlyphs)
int native_gui_text_PreloadGlyphs(int hdc,int x,int y,const unsigned char *text)
{
    volatile DC *dc=screen_if_zero((volatile DC*)hdc);
    volatile int px=x,py=y;
    TextLogFont *font=(TextLogFont*)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int height=multi->font_ops->get_font_height(font,multi);
    if(dc!=&native_gui_screen_dc){
        if(D32(dc,BBK_DC_AT(map_mode))){
            px=mapped(dc,px,0);
            py=mapped(dc,py,4);
        }else{
            px=add32(px,I32(dc,BBK_DC_AT(bounds.left)));
            py=add32(py,I32(dc,BBK_DC_AT(bounds.top)));
        }
    }
    while(*text){
        int pair=*text>128;
        TextDevFont *device=pair?multi:single;
        int count=pair?2:1;
        device->font_ops->get_char_bitmap((TextLogFont*)D32(dc,BBK_DC_AT(font)),device,text,count);
        px=add32(px,pair?height:height>>1);
        text+=count;
    }
    return 1;
}
