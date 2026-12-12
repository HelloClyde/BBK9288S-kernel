/* Independent PaintKey recovery draft. Original range 0203c20c..0203ce06.
 * State/data addresses are verified typed loads, not recovered original names.
 * No machine-code arrays or numbered basic-block interpreter are used. */
#include "native_recovered_calls.h"
#include "native_runtime_integer.h"
#include "native_gui_image_area.h"
extern void native_gui_RectReverse(int,int,int,int,int);
extern unsigned native_runtime_strlen(unsigned);
#define PK_U8(at) (*(volatile unsigned char*)(at))
#define PK_I32(at) (*(volatile int*)(at))
#define PK_IMAGE(at) ((unsigned char*)(at))
static int pk_div(int x,int y){return(int)native_runtime_map_divide((unsigned)x,(unsigned)y);}
static int pk_round16(int x){return(x<0?x+15:x)&~15;}
static int pk_round32(int x){return(x<0?x+31:x)&~31;}
static int pk_round64(int x){return(x<0?x+63:x)&~63;}
static int pk_next10(void){return ((unsigned)PK_U8(0x22a426c)+1)*10<(unsigned)PK_U8(0x22a426d);}
static int pk_next9(void){return ((unsigned)PK_U8(0x22a426c)+1)*9<(unsigned)PK_U8(0x22a426d);}
static int pk_top_left(int x,int y){return(unsigned)x<=15u&&y>=0&&y<=15;}
static int pk_top_right(int x,int y){return(unsigned)(x-145)<=14u&&y>=0&&y<=15;}
static int pk_candidate(int x,int y){return x>=0&&(unsigned)x<native_runtime_strlen(0x22a4238)*8u&&y>15&&y<=31;}
static int pk_box(int x,int y,unsigned at){return x>=PK_I32(at)&&x<=PK_I32(at+8)&&y>=PK_I32(at+4)&&y<=PK_I32(at+12);}
static void pk_image(int dc,int x,int y,unsigned image){native_gui_PutImageArea(dc,x,y,0,0,PK_IMAGE(image));}
static void pk_crop(int dc,int x,int y,int w,int h,unsigned image,int sx,int sy){native_gui_PutSubImageArea(dc,x,y,w,h,PK_IMAGE(image),sx,sy);}
__attribute__((section(".c_native_gui_ime_PaintKey")))
void native_gui_ime_PaintKey(unsigned window,int x,int y,unsigned char action)
{
    unsigned char original_action=action;
    if(action==2)action=1;
    volatile struct native_gui_device_context *context=native_gui_GetClientDC(window);
    int dc=(int)context;
    native_gui_SetInstantPaint(1);
    switch(PK_I32(0x22a4264)){
    case 1:
        if(action==0){
            int cx=pk_round16(x)+1,cy=pk_round16(y)+1;
            if(PK_U8(0x22a4280)==1)pk_crop(dc,cx,cy,15,15,0x2191f50,cx,cy);
            else if(PK_U8(0x22a4280)==0)pk_crop(dc,cx,cy,15,15,0x2192e70,cx,cy);
        }else if((unsigned)(action-1)<=1u){
            if(PK_U8(0x22a4280)==1)pk_image(dc,0,0,0x218f8e0);
            else if(PK_U8(0x22a4280)==0)pk_image(dc,0,0,0x218f150);
        }
        break;
    case 2: case 4:
        if(action==0||action==1){
            if(pk_top_left(x,y)){
                if(PK_U8(0x22a426c))pk_image(dc,0,0,action==0?0x2194cb0:0x2191f00);
            }else if(pk_top_right(x,y)){
                if(pk_next10())pk_image(dc,144,0,action==0?0x2194d00:0x2191eb0);
            }else if(pk_candidate(x,y)){
                native_gui_RectReverse((int)window,pk_round16(x),16,16,16);
            }else if((unsigned)x<=159u&&y>31&&y<=79){
                if(action==0){int cx=pk_round16(x)+1,cy=pk_round16(y)-32+1;pk_crop(dc,cx,cy+32,15,15,0x2191f50,cx,cy);}
                else pk_image(dc,0,32,0x218f8e0);
            }
        }else if(action==2)pk_image(dc,0,32,0x218f8e0);
        break;
    case 8:
        if(action==0||action==1){
            if(pk_top_left(x,y)){
                if(PK_U8(0x22a426c))pk_image(dc,0,0,action==0?0x2194cb0:0x2191f00);
            }else if(pk_top_right(x,y)){
                if(pk_next10())pk_image(dc,144,0,action==0?0x2194d00:0x2191eb0);
            }else if(pk_candidate(x,y))native_gui_RectReverse((int)window,pk_round16(x),16,16,16);
            else if((unsigned)x<=159u&&y>31&&y<=79){
                if(action==1)pk_image(dc,0,32,0x2190f90);
                else if(y<=63){int cx=pk_round32(x)+1;pk_crop(dc,cx,33,31,31,0x2194520,cx,1);}
                else if(x<=127){int cx=pk_round64(x)+1;pk_crop(dc,cx,65,63,15,0x2194520,cx,33);}
                else pk_crop(dc,129,65,31,15,0x2194520,129,33);
            }
        }else if(action==2)pk_image(dc,0,32,0x2190f90);
        break;
    case 16:
        if(action==0){int cx=pk_div(x,40)*40+1,cy=pk_round16(y)+1;pk_crop(dc,cx,cy,39,15,0x2193d90,cx,cy);}
        else if((unsigned)(action-1)<=1u)pk_image(dc,0,0,0x2191720);
        break;
    case 32:
        if(action==0){
            int row=pk_div(y,16),column;
            if((unsigned)(x-2)<=155u)column=pk_div(x-2,13);
            else if(x<=1)column=0;
            else column=11;
            int index=column+row*12;
            if(PK_U8(0x22a4273)==0&&(unsigned)(index-32)<=2u)pk_crop(dc,107,33,38,15,0x21926e0,107,33);
            else{int cx=(int)native_runtime_signed_remainder((unsigned)index,12)*13+3;int cy=pk_div(index,12)*16+1;pk_crop(dc,cx,cy,12,15,PK_U8(0x22a4273)==0?0x21926e0:0x2193600,cx,cy);}
        }else if((unsigned)(action-1)<=1u)pk_image(dc,0,0,PK_U8(0x22a4273)==0?0x2190070:0x2190800);
        break;
    case 64:
        if(pk_box(x,y,0x21cd5a4)){
            int left=PK_I32(0x21cd5a4),top=PK_I32(0x21cd5a8);
            unsigned index=(unsigned)(pk_div(x-left,18)+pk_div(y-top,18)*3);
            if(index<native_runtime_strlen(0x22a4238)/2u){int cx=pk_div(x-left,18)*18+left+1;int cy=pk_div(y-top,18)*18+top;native_gui_RectReverse((int)window,cx,cy+1,17,17);}
        }else if(pk_box(x,y,0x21cd5b4)){
            int top=PK_I32(0x21cd5b8),row=pk_div(y-top,14),cy=row*14+top+1,left=PK_I32(0x21cd5b4);
            if(action==0){
                if(row==3&&!PK_U8(0x22a426c))break;
                if(!(PK_I32(0x22a420c)&2)&&row==1)break;
                if(!(PK_I32(0x22a420c)&4)&&row==2)break;
                pk_crop(dc,left,cy,24,13,0x21956c0,left,cy);
            }else if(action==1){
                if(row==3&&!PK_U8(0x22a426c))break;
                if((unsigned)row<=2u){
                    if(!(PK_I32(0x22a420c)&2)&&row==1)break;
                    if(!(PK_I32(0x22a420c)&4)&&row==2)break;
                    if(row==PK_U8(0x22a4210))break;
                    if(original_action!=2){
                        pk_crop(dc,left,cy,24,13,0x21956c0,left,cy);
                        cy=(int)PK_U8(0x22a4210)*14+PK_I32(0x21cd5b8)+1;
                    }
                }
                pk_crop(dc,left,cy,24,13,0x2194df0,left,cy);
            }
        }else if(pk_box(x,y,0x21cd5c4)){
            int row=pk_div(y-PK_I32(0x21cd5c8),14),cy=row*14+PK_I32(0x21cd5c8)+1,left=PK_I32(0x21cd5c4);
            if(action==0||action==1){
                /* The original page-row test intentionally uses the left top. */
                if(pk_div(y-PK_I32(0x21cd5b8),14)==3&&!pk_next9())break;
                pk_crop(dc,left,cy,24,13,action==0?0x21956c0:0x2194df0,left,cy);
            }
        }
        break;
    case 128:
        if(x>=PK_I32(0x21cd574)&&(unsigned)x<native_runtime_strlen(0x22a4238)*8u&&y>=PK_I32(0x21cd578)&&y<=PK_I32(0x21cd580)){
            native_gui_RectReverse((int)window,pk_round16(x-PK_I32(0x21cd574)),PK_I32(0x21cd578),16,16);
        }else if(x>=PK_I32(0x21cd584)&&x<PK_I32(0x21cd58c)&&y>=PK_I32(0x21cd588)&&y<=PK_I32(0x21cd590)){
            int left=PK_I32(0x21cd584),column=pk_div(x-left,20),cx=column*20+left+1,top=PK_I32(0x21cd588);
            if(action==0){
                if(column==0){if(!PK_U8(0x22a426c))break;}
                else if(column==7){if(!pk_next10())break;}
                else{if(!(PK_I32(0x22a420c)&2)&&column==2)break;if(!(PK_I32(0x22a420c)&4)&&column==3)break;}
                pk_crop(dc,cx,top,19,13,0x2196540,cx,top);
            }else if(action==1){
                if(column==0){if(!PK_U8(0x22a426c))break;}
                else if(column==7){if(!pk_next10())break;}
                else if((unsigned)(column-1)<=2u){
                    if(!(PK_I32(0x22a420c)&2)&&column==2)break;
                    if(!(PK_I32(0x22a420c)&4)&&column==3)break;
                    if(column-1==PK_U8(0x22a4210))break;
                    if(original_action!=2){pk_crop(dc,cx,top,19,13,0x2196540,cx,top);cx=((int)PK_U8(0x22a4210)+1)*20+PK_I32(0x21cd584)+1;}
                }
                pk_crop(dc,cx,top,19,13,0x2195f90,cx,top);
            }
        }
        break;
    default:break;
    }
    native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC(context);
}
