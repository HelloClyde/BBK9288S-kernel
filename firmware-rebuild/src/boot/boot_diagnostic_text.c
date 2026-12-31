/* SPDX-License-Identifier: Apache-2.0 */
#include "native_clock_display.h"
#include "native_gui_boot.h"
#include "native_input_pixels.h"
#include "runtime_format_abi.h"

/* Unlike the calibration string renderer this advances x by one per glyph. */
BOOT_FN(native_input_DrawDiagnosticText)
void native_input_DrawDiagnosticText(int x,int y,const volatile unsigned char *text)
{
    for(unsigned i=0;i<200u && text[i];++i)
        native_input_DrawAsciiGlyph((int)((unsigned)x+i),y,text[i]);
}

BOOT_FN(native_input_FormatHex)
void native_input_FormatHex(unsigned value,unsigned char *out)
{
    for(unsigned i=0;i<8u;++i){
        unsigned digit=(value>>(28u-4u*i))&15u;
        out[i]=(unsigned char)(digit+((digit>9u)?'A'-10:'0'));
    }
    out[8]=0;
}

BOOT_FN(native_input_DrawHex)
void native_input_DrawHex(int x,int y,unsigned value)
{
    unsigned char text[12];
    native_input_FormatHex(value,text);
    native_input_DrawDiagnosticText(x,y,text);
}

BOOT_FN(native_input_DrawDecimal)
void native_input_DrawDecimal(int x,int y,int value)
{
    char text[12];
    native_runtime_sprintf(text,(const char*)BBK_CLOCK_ADDR(decimal_format),value);
    native_input_DrawDiagnosticText(x,y,(const unsigned char*)text);
}
