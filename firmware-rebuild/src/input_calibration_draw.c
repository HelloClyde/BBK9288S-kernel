/* SPDX-License-Identifier: Apache-2.0 - complete stock5CE6/6D8C bodies.
 * Sampling/idle/HALT2 is not implemented by this component. */
#include "native_screen_layout.h"
#include "native_input_draw.h"
#include "native_input_pixels.h"
#include "native_input_glyph.h"
#include "native_input_iram.h"
#include "native_gui_packed_rows.h"
#include "native_runtime_bytes.h"
#define WORD(at) (*(volatile unsigned*)(at))
static __attribute__((always_inline)) inline volatile u8 *screen(unsigned slot)
{return (volatile u8*)WORD(slot);}
FN(native_input_BlitCalibrationBox)
int native_input_BlitCalibrationBox(volatile u8 *destination,int x,int y,int width,int height,const u8 *source)
{
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;
    int rounded=add32(width,3);
    if(rounded<0)rounded=add32(rounded,3);
    int pitch=asr2(rounded);
    int transfer=WORD(BBK_LCD_MODE_ADDR)==1 && destination==screen(BBK_LCD_SHADOW_ADDR);
    unsigned row=(unsigned short)y;
    while((int)row<add32(y,height)){
        native_gui_packed2_BlitRow(transfer?screen(BBK_LCD_FRONT_ADDR):destination,x,(short)row,width,source,0);
        source=(const u8*)((unsigned)source+(unsigned)pitch);
        row=(unsigned short)(row+1u);
    }
    if(transfer)native_input_RotatePortraitScreen();
    return 0;
}
FN(native_input_DrawCalibrationText)
void native_input_DrawCalibrationText(unsigned x,unsigned y,const u8 *text)
{
    unsigned column=(u8)x,row=(u8)y;
    if(!text)return;
    unsigned length=(unsigned short)native_runtime_strlen((unsigned)text);
    if(!length)return;
    unsigned index=0,next=text[0];
    do {
        if(next>0x80u){
            unsigned code=text[index]|((unsigned)text[index+1u]<<8);
            native_input_DrawDoubleByteGlyph(column,row,code);
            index=(unsigned short)(index+2u);
            column=(u8)(column+16u);
        }else{
            native_input_DrawAsciiGlyph((int)column,(int)row,text[index]);
            index=(unsigned short)(index+1u);
            column=(u8)(column+8u);
        }
        next=text[index];
        if(column==WORD(BBK_SCREEN_WIDTH_ADDR)-8u && next>0x80u){
            if((int)row>=sub32((int)WORD(BBK_SCREEN_HEIGHT_ADDR),16))break;
            row=(u8)(row+16u);column=0;
        }
        /* Preserve the original fixed160 wrap even in width240 mode. */
        if(column==BBK_LCD_COLUMNS){
            if((int)row>=sub32((int)WORD(BBK_SCREEN_HEIGHT_ADDR),16))break;
            row=(u8)(row+16u);column=0;
        }
    }while(index!=length);
    if(WORD(BBK_LCD_MODE_ADDR)==1)native_input_RotatePortraitScreen();
}
