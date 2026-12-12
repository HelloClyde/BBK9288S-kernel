/* SPDX-License-Identifier: Apache-2.0 - measured raw-font text rendering. */
#include "native_gui_text_font.h"
typedef int (*TextSetClip)(volatile GC*,int,int,int,int);
typedef int (*TextSetForeground)(volatile GC*,unsigned);
typedef void (*TextFillForeground)(volatile GC*,int,int,int,int);
#define GAL_METHOD(type,offset) ((type)*(volatile unsigned*)((unsigned)native_gui_gal_output+(offset)))
static inline TextLogFont *font_of(volatile DC *dc){return (TextLogFont*)D32(dc,84);}
static inline int map_div(unsigned value,unsigned divisor){return (int)native_runtime_map_divide(value,divisor);}

TEXT_FN(native_gui_text_BlitGlyph)
void native_gui_text_BlitGlyph(volatile GC *gc,int x,int y,int width,int height,unsigned background,unsigned foreground,const unsigned char *bits)
{
    if(width<=0 || height<=0)return;
    int stride=(width+7)/8,sx=0,sy=0;
    int left=gc->clipping?gc->min_x:0,top=gc->clipping?gc->min_y:0;
    /* Preserve the bitmap path's inclusive clipped maximum. */
    int right=gc->clipping?gc->max_x:sub32(gc->width,1);
    int bottom=gc->clipping?gc->max_y:sub32(gc->height,1);
    if(add32(x,sub32(width,1))<left || x>right || add32(y,sub32(height,1))<top || y>bottom)return;
    if(y<top){sy=sub32(top,y);height=sub32(height,sy);y=top;}
    if(x<left){sx=sub32(left,x);width=sub32(width,sx);x=left;}
    if(add32(y,sub32(height,1))>bottom)height=add32(sub32(bottom,y),1);
    if(add32(x,sub32(width,1))>right)width=add32(sub32(right,x),1);
    if(width<=0 || height<=0)return;
    /* Factory text always selects the physical foreground framebuffer global.
     * Reuse the recovered packed pixel provider with that exact destination;
     * its shadow write uses the same original global and enable flag. */
    GC target;const volatile unsigned char *source=(const volatile unsigned char*)gc;
    unsigned char *copy=(unsigned char*)&target;
    for(unsigned i=0;i<sizeof(target);++i)copy[i]=source[i];
    target.pixels=native_gui_text_front_pixels;
    for(int row=0;row<height;++row){
        unsigned offset=(unsigned)add32(sy,row)*(unsigned)stride;
        for(int column=0;column<width;++column){
            unsigned bit=(unsigned)add32(sx,column);
            unsigned value=bits[offset+(bit>>3)]&(0x80u>>(bit&7u));
            native_gui_fb2_DrawPixel(&target,add32(x,column),add32(y,row),value?foreground:background);
        }
    }
}
TEXT_FN(native_gui_text_StartString)
void native_gui_text_StartString(TextLogFont *font)
{
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    if(multi && multi->font_ops->start_str_output)multi->font_ops->start_str_output(font,multi);
    if(single->font_ops->start_str_output)single->font_ops->start_str_output(font,single);
}
TEXT_FN(native_gui_text_CharAdvance)
int native_gui_text_CharAdvance(TextLogFont *font,TextDevFont *device,const unsigned char *text,int bytes,int height)
{
    (void)height;int width;
    if(device->font_ops->get_char_bbox){
        int x=0,y=0;
        device->font_ops->get_char_bbox(font,device,text,bytes,0,0,0,0);
        device->font_ops->get_char_advance(font,device,&x,&y);width=x;
    }else width=device->font_ops->get_char_width(font,device,text,bytes);
    if((font->style&2ull)&&!(device->style&2ull))width=add32(width,1);
    return width;
}
TEXT_FN(native_gui_text_Measure)
void native_gui_text_Measure(volatile DC *dc,TextLogFont *font,const unsigned char *text,int bytes,TextExtent *extent)
{
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int single_height=single->font_ops->get_font_height(font,single),multi_height=0;
    if(multi)multi_height=multi->font_ops->get_font_height(font,multi);
    native_gui_text_StartString(font);
    extent->height=add32(add32(font->size,I32(dc,104)),I32(dc,108));extent->width=0;
    while(bytes){
        int count=multi?multi->charset_ops->len_first_char(text,bytes):0;
        TextDevFont *device=multi;int height=multi_height;
        if(!count){device=single;height=single_height;count=single->charset_ops->len_first_char(text,bytes);if(!count)break;}
        extent->width=add32(extent->width,native_gui_text_CharAdvance(font,device,text,count,height));
        extent->width=add32(extent->width,I32(dc,100));
        bytes=sub32(bytes,count);text+=count;
    }
}
TEXT_FN(native_gui_text_DrawGlyph)
void native_gui_text_DrawGlyph(volatile DC *dc,TextLogFont *font,TextDevFont *device,int *x,int *y,int height,int descent,const unsigned char *text,int bytes)
{
    int out_x=*x,out_y=*y,width=0,bold=0,italic=0,pitch=0;
    if(device->font_ops->get_char_bbox)
        device->font_ops->get_char_bbox(font,device,text,bytes,&out_x,&out_y,&width,&height);
    else{
        width=device->font_ops->get_char_width(font,device,text,bytes);
        out_y=add32(out_y,add32(sub32(font->size,height),descent));
    }
    if((font->style&2ull)&&!(device->style&2ull))bold=1;
    if((font->style&0x100ull)&&!(device->style&0x100ull))italic=sub32(height,1)>>1;
    const void *bitmap;
    if((font->style&4ull)&&device->font_ops->get_char_pixmap)
        bitmap=device->font_ops->get_char_pixmap(font,device,text,bytes,&pitch);
    else bitmap=device->font_ops->get_char_bitmap(font,device,text,bytes);
    if(!bitmap)return;
    int old_x=*x,old_y=*y;
    if(device->font_ops->get_char_advance){
        device->font_ops->get_char_advance(font,device,x,y);
        if(D32(dc,24)!=1 && *y==old_y){
            int left=min(*x,old_x),span=sub32(max(*x,old_x),left);
            TextSetForeground set=GAL_METHOD(TextSetForeground,88);
            if(set)set((volatile GC*)dc->gc,D32(dc,20));
            GAL_METHOD(TextFillForeground,124)((volatile GC*)dc->gc,left,old_y,span,height);
        }
    }else *x=add32(*x,add32(width,bold));
    native_gui_text_BlitGlyph((volatile GC*)dc->gc,out_x,out_y,add32(add32(width,bold),italic),height,D32(dc,20),D32(dc,80),bitmap);
}
TEXT_FN(native_gui_text_DrawString)
int native_gui_text_DrawString(volatile DC *dc,int x,int y,const unsigned char *text,int bytes)
{
    TextLogFont *font=font_of(dc);TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int single_height=single->font_ops->get_font_height(font,single),multi_height=0;
    int single_descent=single->font_ops->get_font_descent(font,single),multi_descent=0;
    if(multi){multi_height=multi->font_ops->get_font_height(font,multi);multi_descent=multi->font_ops->get_font_descent(font,multi);}
    native_gui_text_StartString(font);int original_x=x;y=add32(y,I32(dc,104));
    while(bytes){
        int count=multi?multi->charset_ops->len_first_char(text,bytes):0;
        TextDevFont *device=multi;int height=multi_height,descent=multi_descent;
        if(!count){device=single;height=single_height;descent=single_descent;count=single->charset_ops->len_first_char(text,bytes);if(!count)break;}
        native_gui_text_DrawGlyph(dc,font,device,&x,&y,height,descent,text,count);
        bytes=sub32(bytes,count);x=add32(x,I32(dc,100));text+=count;
    }
    return sub32(x,original_x);
}
TEXT_FN(native_gui_TextOutLen)
int native_gui_TextOutLen(int handle,int x,int y,const signed char *text,int bytes)
{
    if(bytes==0)return 0;
    if(bytes<0)bytes=(int)native_runtime_strlen((unsigned)text);
    volatile DC *dc=screen_if_zero((volatile DC*)(unsigned)handle);
    TextExtent size;native_gui_text_Measure(dc,font_of(dc),(const unsigned char*)text,bytes,&size);
    int logical_width=size.width;
    if(dc!=&native_gui_screen_dc && D32(dc,112))
        logical_width=map_div((unsigned)logical_width*D32(dc,140),D32(dc,124));
    D32(dc,92)=(unsigned)add32(x,logical_width);D32(dc,96)=(unsigned)y;
    if(handle && ((volatile DC*)(unsigned)handle)->flags==0x82 && !native_gui_internal_RefreshDCClip(dc,0))return size.width;
    if(dc!=&native_gui_screen_dc){
        if(!D32(dc,112)){x=add32(x,I32(dc,64));y=add32(y,I32(dc,68));}
        else{
            x=add32(add32(map_div((unsigned)sub32(x,I32(dc,132))*D32(dc,124),D32(dc,140)),I32(dc,64)),I32(dc,116));
            y=add32(add32(map_div((unsigned)sub32(y,I32(dc,136))*D32(dc,128),D32(dc,144)),I32(dc,68)),I32(dc,120));
        }
    }
    Rect rectangle={x,y,add32(add32(x,size.width),1),add32(add32(y,size.height),1)};
    native_gui_NormalizeRect(&rectangle);
    if(!native_gui_IntersectRect(&rectangle,&rectangle,&dc->effective.bound))return -1;
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(native_gui_DoesIntersect(&rectangle,&node->rect)){
            GAL_METHOD(TextSetClip,68)((volatile GC*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            native_gui_text_DrawString(dc,x,y,(const unsigned char*)text,bytes);
        }
    }
    return size.width;
}
