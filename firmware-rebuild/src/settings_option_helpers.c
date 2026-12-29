#include "native_options_ram.h"
/* SPDX-License-Identifier: Apache-2.0 */
#include "settings_option_helpers.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "native_runtime_bytes.h"

FN(native_settings_IndexPoint)
unsigned native_settings_IndexPoint(unsigned output,unsigned index,unsigned x0,unsigned y0,
    unsigned unused_width,unsigned unused_height,unsigned x1,unsigned y1,unsigned columns)
{
    (void)unused_width;(void)unused_height;index=(unsigned char)index;
    unsigned x=x0+native_runtime_signed_remainder(index,columns)*(x1-x0);
    unsigned y=y0+native_runtime_map_divide(index,columns)*(y1-y0);
    U16(output)=(unsigned short)x;U16(output+2)=(unsigned short)y;
    return output;
}

FN(native_settings_PointIndex)
int native_settings_PointIndex(unsigned x,unsigned y,unsigned x0,unsigned y0,
    unsigned xstep_end,unsigned ystep_end,unsigned xcell_end,unsigned ycell_end,
    unsigned columns,unsigned rows,unsigned maximum)
{
    unsigned dx=xstep_end-x0,dy=ystep_end-y0,cw=xcell_end-x0,ch=ycell_end-y0;
    if((int)x>(int)(xcell_end+(columns-1)*dx))return -1;
    unsigned row=native_runtime_map_divide(y-y0,ch);
    unsigned lower=y0+row*ch;
    unsigned lower_ok=(int)y>(int)lower;
    row=native_runtime_map_divide(y-y0,ch);lower=y0+row*ch;
    unsigned upper_ok=(int)y<(int)(lower+dy);
    row=lower_ok&&upper_ok?native_runtime_map_divide(y-y0,ch):~0u;
    unsigned column=native_runtime_map_divide(x-x0,cw);
    lower=x0+column*cw;lower_ok=(int)x>(int)lower;
    column=native_runtime_map_divide(x-x0,cw);lower=x0+column*cw;
    upper_ok=(int)x<(int)(lower+dx);
    column=lower_ok&&upper_ok?native_runtime_map_divide(x-x0,cw):~0u;
    if((int)row>(int)rows)row=~0u;
    if((int)column>(int)columns)column=~0u;
    unsigned index=row*columns+column;
    if((int)row<0||(int)column<0||(int)index<0||(int)index>(int)maximum)return -1;
    return (int)index;
}

FN(native_settings_DrawOptionBitmap)
void native_settings_DrawOptionBitmap(unsigned dc,unsigned x,unsigned y,unsigned width,unsigned height,unsigned option)
{
    option=(unsigned short)option;
    if(option==4||option==10)return;
    unsigned bitmap=U32((unsigned)&BBK_OPTIONS_RAM.bitmap[0]+option*4);if(!bitmap)return;
    if(!width||!height){
        unsigned header=native_runtime_malloc(16);
        native_runtime_memset(header,0,16);
        native_runtime_memcpy(header,U32((unsigned)&BBK_OPTIONS_RAM.bitmap[0]+option*4),16);
        if(!width)width=U16(header+8);
        if(!height)height=U16(header+10);
        native_runtime_free(header);
    }
    native_gui_PutImageArea((int)dc,(int)x,(int)y,(int)width,(int)height,
                            (unsigned char*)U32((unsigned)&BBK_OPTIONS_RAM.bitmap[0]+option*4));
}

FN(native_settings_OptionInit)
unsigned native_settings_OptionInit(unsigned window,unsigned option)
{(void)window;(void)option;return 1;}
