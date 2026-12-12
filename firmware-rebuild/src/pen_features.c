/* SPDX-License-Identifier: Apache-2.0
 * PEN direction-feature body 02075c62..02076a2e. Model data is private input;
 * this file includes no model payload and calls no model-supplied executable.
 * The caller supplies normalized point pairs (0..62), FF00 stroke separators,
 * FFFF terminator, and the observed512-dimension context. Admission/bounds for
 * malformed models/unterminated streams are not added to the original path. */
#include "native_pen_features.h"
extern unsigned native_runtime_map_divide(unsigned,unsigned);

/* Byte-based little-endian access preserves16-bit wrapping without assuming
 * effective-type aliases for the context's declared byte working area. */
static unsigned pen_word(const unsigned char *p){return (unsigned)p[0]|(unsigned)p[1]<<8;}
static int pen_signed_word(const unsigned char *p){unsigned v=pen_word(p);return v<32768u?(int)v:(int)v-65536;}
static void pen_store_word(unsigned char *p,unsigned value){p[0]=(unsigned char)value;p[1]=(unsigned char)(value>>8);}
static int pen_divide(int a,int b){return(int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static int pen_abs(int value){return value<0?-value:value;}

/* Repeated native windows at5e1a..5efc and6534..6616. The table contains90
 * bytes; the observed normalized direction domain reads indices0..67. */
static void pen_direction_weights(const native_pen_model_state *model,int degrees,unsigned weights[4])
{
    int phase=(short)(degrees*24);
    const unsigned char *table=model->data88;
    weights[0]=phase<=1320?table[pen_abs(phase-240)>>4]:phase>7799?table[pen_abs(phase-8880)>>4]:0;
    weights[1]=(unsigned)(phase-4320)<=2160u?table[pen_abs(phase-5400)>>4]:0;
    weights[2]=(unsigned)(phase-5400)<=2160u?table[pen_abs(phase-6480)>>4]:0;
    weights[3]=phase>6479?table[pen_abs(phase-7560)>>4]:0;
}
static void pen_add_cell(unsigned char *plane,int x,int y,const unsigned weights[4],unsigned shift)
{
    unsigned char *cell=plane+y*64+x*8;
    for(unsigned channel=0;channel<4;++channel){
        unsigned char *at=cell+channel*2;
        pen_store_word(at,pen_word(at)+(weights[channel]<<shift));
    }
}
/* Native repeated updates form a spatial kernel:32 at the containing cell,
 * 16 at each parity-selected horizontal/vertical neighbor and8 diagonally.
 * The native edge tests are equivalent to testing the adjacent8x8 cell. */
static void pen_splat_sample(unsigned char *plane,int x,int y,const unsigned weights[4])
{
    int grid_x=x>>2,grid_y=y>>2;
    int cell_x=grid_x>>1,cell_y=grid_y>>1;
    int neighbor_x=cell_x+((grid_x&1)?1:-1);
    int neighbor_y=cell_y+((grid_y&1)?1:-1);
    pen_add_cell(plane,cell_x,cell_y,weights,5);
    if(neighbor_x>=0&&neighbor_x<8)pen_add_cell(plane,neighbor_x,cell_y,weights,4);
    if(neighbor_y>=0&&neighbor_y<8)pen_add_cell(plane,cell_x,neighbor_y,weights,4);
    if(neighbor_x>=0&&neighbor_x<8&&neighbor_y>=0&&neighbor_y<8)
        pen_add_cell(plane,neighbor_x,neighbor_y,weights,3);
}

/* Direction and slope selection at5ca2..5e18, repeated at63c2..6532.
 * Every valid nonaxis ratio has absolute value>=128, so interpolation cannot
 * divide by zero. The two coordinate differences fit signed16 bits. */
static void pen_segment_direction(const native_pen_model_state *model,int x0,int y0,int x1,int y1,int *ratio,int *degrees)
{
    int dx=x1-x0,dy=y1-y0;
    if(dx==0){
        if(dy==0){*degrees=315;*ratio=128;}
        else{*degrees=dy>0?270:90;*ratio=dy>0?32000:-32000;}
        return;
    }
    if(dy==0){*degrees=dx>0?0:180;*ratio=dx>0?32000:-32000;return;}
    *ratio=(short)(pen_abs(dx)>=pen_abs(dy)?pen_divide(dx*128,dy):pen_divide(dy*128,dx));
    int acute=native_pen_AngleFromRatio((short)pen_abs(dx),(short)pen_abs(dy),(const unsigned short*)model->data92);
    if(dx>0)*degrees=dy>0?360-acute:acute;
    else *degrees=dy>0?180+acute:180-acute;
}
static void pen_push_sample(unsigned char **cursor,int x,int y)
{
    pen_store_word(*cursor,(unsigned)x);pen_store_word(*cursor+2,(unsigned)y);*cursor+=4;
}
/* Sampling starts at the model-defined offset and is consumed in reverse,
 * exactly as the native short-coordinate stack. At normalized0..62 there
 * are at most16 step samples plus one optional endpoint (68 scratch bytes). */
static void pen_segment_features(native_pen_context *context,unsigned char *plane,int x0,int y0,int x1,int y1,int endpoint)
{
    int ratio,degrees;
    unsigned weights[4];
    pen_segment_direction(&context->model,x0,y0,x1,y1,&ratio,&degrees);
    pen_direction_weights(&context->model,degrees,weights);
    unsigned char *begin=context->working+(short)context->model.field12*2;
    unsigned char *cursor=begin;
    if(pen_abs(x1-x0)>=pen_abs(y1-y0)){
        if(x0<x1)for(int x=x0;x<x1;x=(short)(x+4))pen_push_sample(&cursor,x,y0+pen_divide((x-x0)*128,ratio));
        else if(x0>x1)for(int x=x0;x>x1;x=(short)(x-4))pen_push_sample(&cursor,x,y0+pen_divide((x-x0)*128,ratio));
    }else{
        if(y0<y1)for(int y=y0;y<y1;y=(short)(y+4))pen_push_sample(&cursor,x0+pen_divide((y-y0)*128,ratio),y);
        else if(y0>y1)for(int y=y0;y>y1;y=(short)(y-4))pen_push_sample(&cursor,x0+pen_divide((y-y0)*128,ratio),y);
    }
    if(endpoint)pen_push_sample(&cursor,x1,y1);
    while(cursor>begin){cursor-=4;pen_splat_sample(plane,pen_signed_word(cursor),pen_signed_word(cursor+2),weights);}
}

/* Public PEN.lib is not assumed: private caller20771e4 passesR6 stream,R7=0,
 * R8 context; R7 is never consumed and the caller ignores the incidentalR4.
 * Every called address in the original CFG is a direct scalar helper. */
__attribute__((used,noinline,section(".c_native_pen_ExtractDirectionFeatures")))
void native_pen_ExtractDirectionFeatures(unsigned char *points,unsigned unused,native_pen_context *context)
{
    (void)unused;
    for(unsigned i=0;i<1024;++i)context->working[i]=0;
    unsigned char *cursor=points;
    /* First plane: successive segments, respecting FF00 stroke boundaries. */
    for(;;){
        int y0=cursor[1];
        if(y0==255)break;
        int x0=cursor[0];cursor+=2;
        if(cursor[0]==255){if(cursor[1]==255)break;cursor+=2;continue;}
        pen_segment_features(context,context->working,x0,y0,cursor[0],cursor[1],cursor[2]==255);
    }
    cursor=points;
    unsigned split=0;
    /* Second plane: overlapping triplets. A middle point distant from both
     * endpoints splits a triplet into its two actual segments on successive
     * iterations; otherwise direction is evaluated across the triplet. */
    for(;;){
        int ax=cursor[0],ay=cursor[1];cursor+=2;
        if(cursor[0]==255){if(cursor[1]==255||cursor[3]==255)break;cursor+=2;}
        int bx=cursor[0],by=cursor[1];cursor+=2;
        if(cursor[0]==255){if(cursor[1]==255||cursor[3]==255)break;cursor+=2;}
        int x1=cursor[0],y1=cursor[1];
        cursor-=2;if(cursor[0]==255)cursor-=2;
        int x0=ax,y0=ay;
        if(split==0){
            if(pen_abs(ax-bx)+pen_abs(ay-by)>7&&pen_abs(x1-bx)+pen_abs(y1-by)>7){
                cursor-=2;if(cursor[0]==255)cursor-=2;
                x1=bx;y1=by;split=1;
            }
        }else if(split==1){x0=bx;y0=by;split=0;}
        pen_segment_features(context,context->working+512,x0,y0,x1,y1,cursor[2]==255);
    }
    /* Original6a quantization reads signed accumulated words and maps each
     * through an unsigned threshold table using low0/high181/mid90. */
    for(unsigned offset=0;offset<1024;offset+=2){
        int value=pen_signed_word(context->working+offset);
        int low=0,high=181,mid=90;
        do{
            if(value>(int)pen_word(context->model.data96+mid*2))low=mid;
            else high=mid;
            mid=(short)((low+high)>>1);
        }while(mid!=low);
        pen_store_word(context->working+offset,(unsigned)mid);
    }
}
