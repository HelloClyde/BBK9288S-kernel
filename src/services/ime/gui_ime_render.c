/* SPDX-License-Identifier: Apache-2.0 - IME keyboard and page-button paint. */
#include "native_ime_state_ram.h"
#include "native_ime_input.h"
#include "native_gui_ime.h"
#include "native_gui_image_area.h"
#include "native_gui_frames.h"
#include "basic_controls_abi.h"
#include "native_recovered_calls.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define RW(a) (*(volatile unsigned*)(a))
#define RI(a) (*(volatile int*)(a))
#define RB(a) (*(volatile unsigned char*)(a))
static void image(int dc,int x,int y,int width,int height,unsigned asset)
{native_gui_PutImageArea(dc,x,y,width,height,(unsigned char*)asset);}
static void crop(int dc,int x,int y,int width,int height,unsigned asset,int sx,int sy)
{native_gui_PutSubImageArea(dc,x,y,width,height,(unsigned char*)asset,sx,sy);}
static void header_lines(int dc)
{
    native_gui_MoveTo((unsigned)dc,0,0);native_gui_LineTo((unsigned)dc,159,0);
    native_gui_MoveTo((unsigned)dc,0,15);native_gui_LineTo((unsigned)dc,159,15);
}
FN(native_gui_ime_DrawKeyboard)
int native_gui_ime_DrawKeyboard(int dc)
{
    switch(RW(IME_MODE_ADDR(mode))){
    case BKI_IME_NONE:image(dc,0,0,160,48,IME_IMAGE(lowercase));break;
    case BIM_IME_ENGLISH:
        if(RB(IME_WINDOW_ADDR(lowercase))==1)image(dc,0,0,160,48,IME_IMAGE(lowercase));
        else if(RB(IME_WINDOW_ADDR(lowercase))==0)image(dc,0,0,160,48,IME_IMAGE(uppercase));
        break;
    case BIM_IME_PINYIN:case BIM_IME_WUBI:case BIM_IME_BIHUA:
        header_lines(dc);image(dc,0,0,16,16,IME_IMAGE(previous_page));
        image(dc,144,0,16,16,IME_IMAGE(next_page));
        image(dc,0,32,160,48,RW(IME_MODE_ADDR(mode))==BIM_IME_BIHUA?IME_IMAGE(strokes):IME_IMAGE(lowercase));break;
    case BIM_IME_SHUZI:image(dc,0,0,160,48,IME_IMAGE(digits));break;
    case BIM_IME_FUHAO:image(dc,0,0,160,48,RB(IME_MODE_ADDR(layout))==1?IME_IMAGE(punctuation_b):IME_IMAGE(punctuation_a));break;
    case BIM_IME_SHOUXIE:{
        image(dc,0,0,0,0,IME_IMAGE(grid));
        int x=RI(IME_KEY(key_areas[4].left)),y=RI(IME_KEY(key_areas[4].top))+RB(IME_RECOGNITION_ADDR(choice))*14+1;
        crop(dc,x,y,24,13,IME_IMAGE(grid_down),x,y);break;
    }
    case BIM_IME_QPSHOUXIE:{
        image(dc,0,0,0,0,IME_IMAGE(row));
        int x=RI(IME_KEY(key_areas[1].left))+(RB(IME_RECOGNITION_ADDR(choice))+1)*20+1,y=RI(IME_KEY(key_areas[1].top));
        crop(dc,x,y,19,13,IME_IMAGE(row_down),x,y);break;
    }
    default:return 0;
    }
    return 1;
}
FN(native_gui_ime_PaintPage)
void native_gui_ime_PaintPage(unsigned window)
{
    volatile DC *context=native_gui_BeginPaint(window);int dc=(int)context;
    unsigned mode=RW(IME_MODE_ADDR(mode)),page=RB(IME_MODE_ADDR(page)),count=RB(IME_MODE_ADDR(count));
    if(mode==BIM_IME_PINYIN||mode==BIM_IME_WUBI||mode==BIM_IME_BIHUA){
        image(dc,0,0,0,0,page?IME_IMAGE(previous_page):IME_IMAGE(previous_page_disabled));
        image(dc,144,0,0,0,(page+1)*10u<count?IME_IMAGE(next_page):IME_IMAGE(next_page_disabled));
    }else if(mode==BIM_IME_SHOUXIE){
        int x=RI(IME_KEY(key_areas[4].left)),y=RI(IME_KEY(key_areas[4].top))+43;
        if(!page)image(dc,x,y,0,0,IME_IMAGE(grid_previous_disabled));
        else crop(dc,x,y,24,13,IME_IMAGE(grid),x,y);
        x=RI(IME_KEY(key_areas[5].left));y=RI(IME_KEY(key_areas[5].top))+43;
        if((page+1)*9u>=count)image(dc,x,y,0,0,IME_IMAGE(grid_next_disabled));
        else crop(dc,x,y,24,13,IME_IMAGE(grid),x,y);
        x=RI(IME_KEY(key_areas[4].left));y=RI(IME_KEY(key_areas[4].top));
        if(!(RW(IME_RECOGNITION_ADDR(available))&2u))image(dc,x,y+15,24,13,IME_IMAGE(grid_column_1_disabled));
        if(!(RW(IME_RECOGNITION_ADDR(available))&4u))image(dc,x,y+29,24,13,IME_IMAGE(grid_column_2_disabled));
    }else if(mode==BIM_IME_QPSHOUXIE){
        int x=RI(IME_KEY(key_areas[1].left))+1,y=RI(IME_KEY(key_areas[1].top));
        if(!page)image(dc,x,y,0,0,IME_IMAGE(row_previous_disabled));
        else crop(dc,x,y,19,13,IME_IMAGE(row),x,y);
        x=RI(IME_KEY(key_areas[1].left))+141;
        if((page+1)*10u>=count)image(dc,x,y,0,0,IME_IMAGE(row_next_disabled));
        else crop(dc,x,y,19,13,IME_IMAGE(row),x,y);
        x=RI(IME_KEY(key_areas[1].left));
        if(!(RW(IME_RECOGNITION_ADDR(available))&2u))image(dc,x+41,y,19,13,IME_IMAGE(row_column_2_disabled));
        if(!(RW(IME_RECOGNITION_ADDR(available))&4u))image(dc,x+61,y,19,13,IME_IMAGE(row_column_3_disabled));
    }
    native_gui_EndPaint(window,context);
}
