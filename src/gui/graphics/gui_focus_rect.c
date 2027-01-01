/* SPDX-License-Identifier: Apache-2.0 - native XOR focus border with owned strips. */
#include "paint_abi.h"
#include "native_gui_treeview.h"
static int focus_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    return add32(add32((int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis)),I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
static void invert_alternate(unsigned char *first,unsigned char *second,int pixels,int bytes,unsigned mask)
{
    for(int x=0;x<pixels;x+=2)for(int byte=0;byte<bytes;++byte){
        unsigned offset=(unsigned)x*(unsigned)bytes+(unsigned)byte;
        first[offset]=(unsigned char)(first[offset]^mask);second[offset]=(unsigned char)(second[offset]^mask);
    }
}
FN(native_gui_FocusRect)
void native_gui_FocusRect(int handle,int x1,int y1,int x2,int y2)
{
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    int bytes=native_gui_gal_output->bytes_fn((volatile GC*)dc->gc);unsigned mask=255;
    if(bytes==1){
        int bits=native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)dc->gc);
        if((unsigned)bits>8)return;
        mask=(~(255u<<((unsigned)bits&31u)))&255u;
    }
    if(handle&&dc->flags==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    x1=focus_map(dc,x1,0);y1=focus_map(dc,y1,4);x2=focus_map(dc,x2,0);y2=focus_map(dc,y2,4);
    int left=x1<x2?x1:x2,right=x1<x2?x2:x1;
    int top=y1<y2?y1:y2,bottom=y1<y2?y2:y1;
    Rect intersection={left,top,right,bottom};native_gui_NormalizeRect(&intersection);
    if(!native_gui_IntersectRect(&intersection,&intersection,&dc->effective.bound))return;
    int width=add32(sub32(right,left),1),interior=sub32(sub32(bottom,top),1);
    unsigned char *allocation=0,*upper=0,*lower=0,*leading=0,*trailing=0;
    if(width!=0&&interior!=0){
        unsigned row=(unsigned)width*(unsigned)bytes,column=(unsigned)interior*(unsigned)bytes;
        allocation=(unsigned char*)native_runtime_malloc((row+column)*2u);
        if(allocation){
            struct T_GAL_GraphicContext *gc=(struct T_GAL_GraphicContext*)dc->gc;
            if(width>0){
                upper=allocation;lower=allocation+row;
                native_gui_gal_output->get_box(gc,left,top,width,1,upper);
                native_gui_gal_output->get_box(gc,left,bottom,width,1,lower);
                invert_alternate(upper,lower,width,bytes,mask);
            }
            if(interior>0){
                leading=allocation+row*2u;trailing=leading+column;
                native_gui_gal_output->get_box(gc,left,add32(top,1),1,interior,leading);
                native_gui_gal_output->get_box(gc,right,add32(top,1),1,interior,trailing);
                invert_alternate(leading,trailing,interior,bytes,mask);
            }
            for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
                if(!native_gui_DoesIntersect(&intersection,&node->rect))continue;
                native_gui_gal_output->set_clipping((volatile GC*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
                if(upper){
                    native_gui_gal_output->put_box((volatile GC*)dc->gc,left,top,width,1,upper);
                    native_gui_gal_output->put_box((volatile GC*)dc->gc,left,bottom,width,1,lower);
                }
                if(leading){
                    native_gui_gal_output->put_box((volatile GC*)dc->gc,left,add32(top,1),1,interior,leading);
                    native_gui_gal_output->put_box((volatile GC*)dc->gc,right,add32(top,1),1,interior,trailing);
                }
            }
        }
    }
    native_runtime_free((unsigned)allocation);
}
