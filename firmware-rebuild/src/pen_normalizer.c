/* SPDX-License-Identifier: Apache-2.0
 * Native207563c..2075bd8: point normalization and weighted marginal CDFs.
 * The caller supplies byte coordinate pairs, FF00 stroke separators and a
 * FFFF terminator. The unused ABI slot is not a length. No model data or
 * callbacks are consumed here; only context working bytes0..255 are written. */
#include "native_pen_normalizer.h"
extern unsigned native_runtime_map_divide(unsigned,unsigned);
static unsigned norm_word(const unsigned char *p){return(unsigned)p[0]|(unsigned)p[1]<<8;}
static void norm_store(unsigned char *p,unsigned v){p[0]=(unsigned char)v;p[1]=(unsigned char)(v>>8);}
static int norm_abs(int v){return v<0?-v:v;}
/* The factory inner loop adds once for every source coordinate in the
 * intersection[low,high]and[bin-2,bin+2]. Count that finite intersection
 * directly; the final unsigned16 accumulation remains modulo65536. */
static void norm_add_projection(unsigned char *bins,int first,int last,int amount)
{
    int low=first<last?first:last,high=first>last?first:last;
    int begin=low-2,end=high+2;if(begin<0)begin=0;if(end>63)end=63;
    for(int bin=begin;bin<=end;++bin){
        int a=bin-2,b=bin+2;if(a<low)a=low;if(b>high)b=high;
        unsigned char *at=bins+bin*2;
        norm_store(at,norm_word(at)+(unsigned)((b-a+1)*amount));
    }
}
__attribute__((used,noinline,section(".c_native_pen_NormalizeStrokeFeatures")))
void native_pen_NormalizeStrokeFeatures(unsigned char *points,unsigned unused,native_pen_context *context)
{
    (void)unused;
    int min_x=points[0],max_x=min_x,min_y=points[1],max_y=min_y;
    unsigned char *cursor=points;
    while(cursor[1]!=255){
        if(cursor[0]!=255){
            int x=cursor[0],y=cursor[1];
            if(x<min_x)min_x=x;if(x>max_x)max_x=x;
            if(y<min_y)min_y=y;if(y>max_y)max_y=y;
        }
        cursor+=2;
    }
    int width=max_x-min_x,height=max_y-min_y;
    int x_divisor,y_divisor;
    if(width>height*4)x_divisor=y_divisor=width+1;
    else if(height>width*4)x_divisor=y_divisor=height+1;
    else{x_divisor=width+1;y_divisor=height+1;}
    for(cursor=points;cursor[1]!=255;cursor+=2){
        if(cursor[0]!=255){
            cursor[0]=(unsigned char)native_runtime_map_divide((unsigned)((cursor[0]-min_x)*63),(unsigned)(short)x_divisor);
            cursor[1]=(unsigned char)native_runtime_map_divide((unsigned)((cursor[1]-min_y)*63),(unsigned)(short)y_divisor);
        }
    }
    unsigned char *x_bins=context->working,*y_bins=context->working+128;
    for(unsigned bin=0;bin<64;++bin){norm_store(x_bins+bin*2,30);norm_store(y_bins+bin*2,30);}
    cursor=points;if(cursor[0]==255)cursor+=2;
    for(;;){
        int y0=cursor[1];if(y0==255)break;
        int x0=cursor[0];cursor+=2;
        if(cursor[0]==255){if(cursor[1]==255)break;cursor+=2;continue;}
        int x1=cursor[0],y1=cursor[1];
        if(x0==x1&&y0==y1)continue;
        int dx=norm_abs(x1-x0),dy=norm_abs(y1-y0);
        if(dy>dx){
            short ratio=(short)native_runtime_map_divide((unsigned)((dy+1)*64),(unsigned)(dx+1));
            int minor_weight=((int)ratio*5)>>6;
            norm_add_projection(y_bins,y0,y1,5);
            norm_add_projection(x_bins,x0,x1,minor_weight);
        }else{
            short ratio=dx?(short)native_runtime_map_divide((unsigned)((dx+1)*64),(unsigned)(dy+1)):64;
            int minor_weight=((int)ratio*5)>>6;
            norm_add_projection(x_bins,x0,x1,5);
            norm_add_projection(y_bins,y0,y1,minor_weight);
        }
    }
    unsigned x_total=0,y_total=0;
    for(unsigned bin=0;bin<64;++bin){x_total+=norm_word(x_bins+bin*2);y_total+=norm_word(y_bins+bin*2);}
    unsigned x_sum=0,y_sum=0;
    for(unsigned bin=0;bin<64;++bin){
        x_sum+=norm_word(x_bins+bin*2);y_sum+=norm_word(y_bins+bin*2);
        norm_store(x_bins+bin*2,native_runtime_map_divide((x_sum<<6)-x_sum,x_total));
        norm_store(y_bins+bin*2,native_runtime_map_divide((y_sum<<6)-y_sum,y_total));
    }
    norm_store(x_bins+126,63);norm_store(y_bins+126,63);
    cursor=points;if(cursor[0]==255)cursor+=2;
    while(cursor[1]!=255){
        if(cursor[0]!=255){
            cursor[0]=(unsigned char)norm_word(x_bins+(unsigned)cursor[0]*2);
            cursor[1]=(unsigned char)norm_word(y_bins+(unsigned)cursor[1]*2);
        }
        cursor+=2;
    }
}
