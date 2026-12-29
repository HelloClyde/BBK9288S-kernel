/* SPDX-License-Identifier: Apache-2.0
 * Alternative packed text renderer. The drawing loop uses the font
 * implementation's own width, descent, bitmap and advance operations. */
#include "native_gui_text_font.h"

u32 native_gui_text_GlyphScratch(void);
void native_gui_text_FillPixels(volatile u8*,unsigned,int,int);
int native_gui_text_ExpandMask(int,int,const u8*,unsigned,volatile u8*,unsigned,unsigned);
int native_gui_text_PutMask(volatile GC*,int,int,int,int,volatile u8*);

#define STYLE_BOLD       0x00000002u
#define STYLE_PIXMAP     0x00000004u
#define STYLE_ITALIC     0x00000100u
#define STYLE_UNDERLINE  0x00100000u
#define STYLE_STRIKE     0x01000000u

static inline TextLogFont *current_font(volatile DC *dc)
{
    return (TextLogFont *)D32(dc,BBK_DC_AT(font));
}

static inline void set_ink(volatile DC *dc,unsigned color)
{
    if(native_gui_gal_output->set_foreground)
        native_gui_gal_output->set_foreground((volatile GC *)dc->gc,color);
}

static void rule(volatile u8 *buffer,int pitch,int row,unsigned color,int span,int size)
{
    unsigned offset=(unsigned)pitch*(unsigned)row;
    if(offset>=1024u || span<0 || span>1024 || size<1 || size>4 ||
       (unsigned)(span*size)>1024u-offset)return;
    native_gui_text_FillPixels(buffer+offset,color,span,size);
}

TEXT_FN(native_gui_text_DrawPackedGlyph)
void native_gui_text_DrawPackedGlyph(volatile DC *dc,TextLogFont *font,TextDevFont *dev,
        int *x,int *y,int height,int descent,const unsigned char *text,int length)
{
    int gx=*x,gy=*y,w,h;
    if(dev->font_ops->get_char_bbox){
        dev->font_ops->get_char_bbox(font,dev,text,length,&gx,&gy,&w,&h);
    }else{
        w=dev->font_ops->get_char_width(font,dev,text,length);
        h=height;
        gy=add32(gy,add32(sub32(font->size,height),descent));
    }
    unsigned synthetic=(unsigned)font->style&~(unsigned)dev->style;
    int bold=!!(synthetic&STYLE_BOLD);
    int italic=(synthetic&STYLE_ITALIC)?sub32(h,1)>>1:0;
    int pitch=0,pixmap_pitch=0;
    const u8 *bitmap;
    if((font->style&STYLE_PIXMAP) && dev->font_ops->get_char_pixmap)
        bitmap=dev->font_ops->get_char_pixmap(font,dev,text,length,&pixmap_pitch);
    else bitmap=dev->font_ops->get_char_bitmap(font,dev,text,length);
    if(!bitmap)return;
    int old_x=*x,old_y=*y;
    if(dev->font_ops->get_char_advance){
        dev->font_ops->get_char_advance(font,dev,x,y);
        if(D32(dc,BBK_DC_AT(background_mode))!=1 && *y==old_y){
            int left=min(*x,old_x),span=sub32(max(*x,old_x),left);
            set_ink(dc,D32(dc,BBK_DC_AT(background)));
            native_gui_gal_output->fill_box((volatile GC *)dc->gc,left,old_y,span,height,D32(dc,BBK_DC_AT(background)));
        }
    }else *x=add32(*x,add32(w,bold));

    int size=native_gui_gal_output->bytes_fn((volatile GC *)dc->gc);
    volatile u8 *scratch=(volatile u8 *)native_gui_text_GlyphScratch();
    int span=add32(add32(w,bold),italic);
    /* The fixed scratch holds at most 102 ten-byte rows, with eight
     * payload bytes per row, and a full-width save for transparent text. */
    if(w<0 || w>32 || h<0 || h>102 || span<0 || span>84)return;
    if(D32(dc,BBK_DC_AT(background_mode))==1 || italic){
        if(size<1 || size>4 || span*h*size>1024)return;
        native_gui_gal_output->get_box((SDKGC *)dc->gc,gx,gy,span,h,(void *)scratch);
    }
    if(!(font->style&STYLE_PIXMAP) || !dev->font_ops->get_char_pixmap){
        pitch=native_gui_text_ExpandMask(w,h,bitmap,(unsigned)size,scratch,D32(dc,BBK_DC_AT(background)),D32(dc,BBK_DC_AT(text_colour)));
    }
    if(!dev->font_ops->get_char_bbox){
        if(font->style&STYLE_UNDERLINE)
            rule(scratch,pitch,sub32(sub32(height,descent),1),D32(dc,BBK_DC_AT(text_colour)),span,size);
        if(font->style&STYLE_STRIKE)
            rule(scratch,pitch,sub32(height>>1,1),D32(dc,BBK_DC_AT(text_colour)),span,size);
    }
    native_gui_text_PutMask((volatile GC *)dc->gc,gx,gy,span,h,scratch);
    if(dev->font_ops->get_char_bbox){
        set_ink(dc,D32(dc,BBK_DC_AT(text_colour)));
        if(font->style&STYLE_UNDERLINE){
            int row=sub32(height,descent);
            native_gui_gal_output->line((volatile GC *)dc->gc,old_x,add32(old_y,row),*x,add32(*y,row),D32(dc,BBK_DC_AT(text_colour)));
        }
        if(font->style&STYLE_STRIKE){
            int row=height>>1;
            native_gui_gal_output->line((volatile GC *)dc->gc,old_x,add32(old_y,row),*x,add32(*y,row),D32(dc,BBK_DC_AT(text_colour)));
        }
    }
}

TEXT_FN(native_gui_text_DrawPackedString)
int native_gui_text_DrawPackedString(volatile DC *dc,int x,int y,const u8 *text,int bytes)
{
    int original_x=x;
    TextLogFont *font=current_font(dc);
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int sh=single->font_ops->get_font_height(font,single);
    int sd=single->font_ops->get_font_descent(current_font(dc),single);
    int mh=0,md=0;
    if(multi){
        mh=multi->font_ops->get_font_height(current_font(dc),multi);
        md=multi->font_ops->get_font_descent(current_font(dc),multi);
    }
    native_gui_text_StartString(current_font(dc));
    y=add32(y,I32(dc,BBK_DC_AT(above_extra)));
    while(bytes){
        int n=multi?multi->charset_ops->len_first_char(text,bytes):0;
        if(n)native_gui_text_DrawPackedGlyph(dc,current_font(dc),multi,&x,&y,mh,md,text,n);
        else{
            n=single->charset_ops->len_first_char(text,bytes);
            if(!n)break;
            native_gui_text_DrawPackedGlyph(dc,current_font(dc),single,&x,&y,sh,sd,text,n);
        }
        bytes=sub32(bytes,n);
        x=add32(x,I32(dc,BBK_DC_AT(character_extra)));
        text+=n;
    }
    return sub32(x,original_x);
}
