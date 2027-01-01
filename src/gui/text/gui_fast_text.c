/* SPDX-License-Identifier: Apache-2.0
 * 02024bb0, 02024d0c and SDK FastTextOutLen (02024e8e).
 * The fast renderer draws packed monochrome glyphs directly. The selected
 * device and bitmap length come from the original SDK font operations.
 */
#include "native_screen_layout.h"
#include "native_gui_text_font.h"
#include "native_input_pixels.h"

_Static_assert(offsetof(TextLogFont,size)==56 &&
               offsetof(TextLogFont,sbc_devfont)==64 &&
               offsetof(TextLogFont,mbc_devfont)==68 &&
               offsetof(TextDevFont,font_ops)==88,"fast text font layout");
_Static_assert(offsetof(TextFontOps,get_font_height)==16 &&
               offsetof(TextFontOps,get_font_descent)==28 &&
               offsetof(TextFontOps,get_char_width)==0 &&
               offsetof(TextFontOps,get_char_bitmap)==40,"fast text callbacks");

static int map_axis(volatile DC *dc,unsigned axis,int coordinate)
{
    unsigned value=(unsigned)coordinate-D32(dc,BBK_DC_AT(logical_x)+axis);
    value*=D32(dc,BBK_DC_AT(viewport_width)+axis);
    value=native_runtime_map_divide(value,D32(dc,BBK_DC_AT(logical_width)+axis));
    value+=D32(dc,BBK_DC_AT(bounds.left)+axis);
    value+=D32(dc,BBK_DC_AT(viewport_x)+axis);
    return (int)value;
}

static inline TextLogFont *current_font(volatile DC *dc)
{
    return (TextLogFont *)D32(dc,BBK_DC_AT(font));
}

static int fast_glyph(int hdc,int x,int y,const unsigned char *glyph,int length,unsigned char mode)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    if(dc!=&native_gui_screen_dc){
        if(D32(dc,BBK_DC_AT(map_mode))){
            x=map_axis(dc,0,x);
            y=map_axis(dc,4,y);
        }else{
            x=(int)((unsigned)x+D32(dc,BBK_DC_AT(bounds.left)));
            y=(int)((unsigned)y+D32(dc,BBK_DC_AT(bounds.top)));
        }
    }
    TextLogFont *font=current_font(dc);
    TextDevFont *device=length==1 ? font->sbc_devfont : font->mbc_devfont;
    int height=device->font_ops->get_font_height(font,device);
    int descent=device->font_ops->get_font_descent(current_font(dc),device);
    int width=device->font_ops->get_char_width(current_font(dc),device,glyph,length);
    font=current_font(dc);
    y=(int)((unsigned)y+(unsigned)font->size-(unsigned)height+(unsigned)descent);
    const unsigned char *bitmap=device->font_ops->get_char_bitmap(font,device,glyph,length);
    if(!bitmap)return 0;
    int stride=(int)((unsigned)width+7u)/8;
    int size=(int)((unsigned)height*(unsigned)stride);
    unsigned destination;
    if(W32(BBK_LCD_SHADOW_ENABLED_ADDR,0))destination=W32(BBK_LCD_SHADOW_ADDR,0);
    else destination=W32(dc->gc,offsetof(struct raster_gc,pixels));
    native_input_DrawMonoGlyph((volatile unsigned char *)destination,x,y,bitmap,width,height,size,mode);
    return width;
}

TEXT_FN(native_gui_text_FastSingleGlyph)
int native_gui_text_FastSingleGlyph(int hdc,int x,int y,unsigned char code,unsigned raw_mode)
{
    /* Only byte zero is written at SP+24. The trailing scratch byte has
     * no specified value. Stock SBC codes 00..80 cannot select a variant. */
    unsigned char glyph[2];
    glyph[0]=code;
    return fast_glyph(hdc,x,y,glyph,1,(unsigned char)raw_mode);
}

TEXT_FN(native_gui_text_FastDoubleGlyph)
int native_gui_text_FastDoubleGlyph(int hdc,int x,int y,unsigned short code,unsigned raw_mode)
{
    unsigned char glyph[2];
    glyph[0]=(unsigned char)code;
    glyph[1]=(unsigned char)(code>>8);
    return fast_glyph(hdc,x,y,glyph,2,(unsigned char)raw_mode);
}

TEXT_FN(native_gui_FastTextOutLen)
int native_gui_FastTextOutLen(int hdc,int x,int y,signed char *text,int length,unsigned char mode)
{
    /* On entry R4 contains mode. Only length==0 calls strlen. A negative
     * length skips the loop and returns mode. With text the last width,
     * not the accumulated x coordinate, is the return value. */
    /* Legacy callers use only the low byte of the sixth stack word. */
    volatile unsigned char mode_byte=mode;
    mode=mode_byte;
    int result=mode;
    if(!length)result=length=(int)native_runtime_strlen((unsigned)text);
    const volatile unsigned char *p=(const volatile unsigned char *)text;
    unsigned used=0;
    while((int)used<length){
        /* The stock dispatcher fetches both bytes even for a single code.
         * A final lead byte consumes the trailing byte beyond length. */
        unsigned lead=p[0];
        unsigned next=p[1];
        if(lead>0x80){
            result=native_gui_text_FastDoubleGlyph(hdc,x,y,(unsigned short)(lead|(next<<8)),mode);
            p+=2;
            used+=2;
        }else{
            result=native_gui_text_FastSingleGlyph(hdc,x,y,(unsigned char)lead,mode);
            ++p;
            ++used;
        }
        x=(int)((unsigned)x+(unsigned)result);
    }
    return result;
}

