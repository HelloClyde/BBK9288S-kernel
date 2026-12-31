/* SPDX-License-Identifier: Apache-2.0
 * Factory exception screen. Values are written straight to the packed
 * 2-bit frame buffer without involving GUI windows, fonts, or a heap. */
#include "native_fault_frame.h"
#include "native_lcd_pixels.h"
#include "native_fault_alarm_rom.h"
#include "native_board_registers.h"
_Static_assert(C33_REG_ADDR(BBK_LCD_AXIS.second)==0x380042u,"LCD halfword pitch minus one");
#include "runtime_format_abi.h"
#include "native_runtime_integer.h"

#define LCD_WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define LCD_BYTE(a) (*(volatile unsigned char *)(unsigned)(a))
#define LCD_BASE BBK_LCD_PORTRAIT
#define CRASH_LINE ((char *)0x22f8bc4u)

FORMAT_FN(native_fault_RowStride)
unsigned native_fault_RowStride(void)
{
    return 2u*(BBK_LCD_AXIS.second+1u);
}

FORMAT_FN(native_fault_Clear)
void native_fault_Clear(unsigned colour)
{
    unsigned count=native_fault_RowStride()*60u;
    unsigned fill=LCD_WORD(BBK_FAULT_FIELD(colours)+4u*colour);
    for(unsigned i=0;i<count;++i)LCD_WORD(LCD_BASE+4u*i)=fill;
}

FORMAT_FN(native_fault_DrawCharacter)
void native_fault_DrawCharacter(int col,int row,unsigned char code)
{
    unsigned glyph=BBK_FAULT_FIELD(glyphs)+8u*code;
    unsigned address=LCD_BASE+(int)((unsigned)col*8u)/4
                     +(unsigned)row*18u*native_fault_RowStride();
    for(unsigned i=0;i<8;++i){
        unsigned left=LCD_BYTE(BBK_FAULT_FIELD(nibbles)+(LCD_BYTE(glyph)>>4));
        unsigned right=LCD_BYTE(BBK_FAULT_FIELD(nibbles)+(LCD_BYTE(glyph)&15u));
        ++glyph;
        for(unsigned repeat=0;repeat<2;++repeat){
            LCD_BYTE(address)=left;
            LCD_BYTE(address+1u)=right;
            address+=native_fault_RowStride();
        }
    }
    LCD_BYTE(address)=255;
    LCD_BYTE(address+1u)=255;
    address+=native_fault_RowStride();
    LCD_BYTE(address)=255;
    LCD_BYTE(address+1u)=255;
}

FORMAT_FN(native_fault_DrawString)
void native_fault_DrawString(int col,int row,const char *text)
{
    unsigned x=(unsigned)col*8u,y=(unsigned)row*18u;
    for(;;){
        unsigned char c=(unsigned char)*text++;
        if(!c)return;
        if(c=='\n'){
            x=0;
            y+=18;
        }else{
            int line=(int)native_runtime_map_divide(y,18u);
            native_fault_DrawCharacter((int)x/8,line,c);
            x+=8;
        }
    }
}

FORMAT_FN(native_fault_Display)
void native_fault_Display(unsigned reason,const volatile struct NativeFaultFrame *frame)
{
    /* The two saved words start at byte 72. SP is the address following
     * them, not the contents of a third saved word. */
    native_fault_Clear(0);
    native_fault_DrawString(0,0,(const char *)BBK_FAULT_FIELD(halted));
    native_fault_DrawString(0,1,(const char *)BBK_FAULT_FIELD(reset));
    native_runtime_sprintf(CRASH_LINE,(const char *)BBK_FAULT_FIELD(psr),frame->psr);
    native_fault_DrawString(0,5,CRASH_LINE);
    native_runtime_sprintf(CRASH_LINE,(const char *)BBK_FAULT_FIELD(pc),frame->pc);
    native_fault_DrawString(0,6,CRASH_LINE);
    native_runtime_sprintf(CRASH_LINE,(const char *)BBK_FAULT_FIELD(sp),(unsigned)(frame+1));
    native_fault_DrawString(0,7,CRASH_LINE);
    native_fault_DrawString(0,8,(const char *)(BBK_FAULT_FIELD(reason)+16u*reason));
}
