/* SPDX-License-Identifier: Apache-2.0 - original rectangle text layout. */
#include "native_gui_text_font.h"
#include "native_gui_text_draw.h"
void native_gui_GetBoundRect(volatile Rect*,const volatile Rect*,const volatile Rect*);

#define DRAW_CENTER 1u
#define DRAW_RIGHT 2u
#define DRAW_VCENTER 4u
#define DRAW_BOTTOM 8u
#define DRAW_WORDBREAK 16u
#define DRAW_SINGLELINE 32u
#define DRAW_EXPANDTABS 64u
#define DRAW_TABSTOP 128u
#define DRAW_NOCLIP 256u
#define DRAW_CALCRECT 1024u

static TextLogFont *draw_font(volatile DC *dc){return (TextLogFont*)D32(dc,BBK_DC_AT(font));}
static int product(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static int divide(unsigned a,unsigned b){return (int)native_runtime_map_divide(a,b);}
static int to_screen(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    int client=I32(dc,axis?BBK_DC_AT(bounds.top):BBK_DC_AT(bounds.left));
    if(!D32(dc,BBK_DC_AT(map_mode)))return add32(value,client);
    return add32(add32(divide((unsigned)sub32(value,I32(dc,axis?BBK_DC_AT(logical_y):BBK_DC_AT(logical_x)))*D32(dc,axis?BBK_DC_AT(viewport_height):BBK_DC_AT(viewport_width)),D32(dc,axis?BBK_DC_AT(logical_height):BBK_DC_AT(logical_width))),client),I32(dc,axis?BBK_DC_AT(viewport_y):BBK_DC_AT(viewport_x)));
}
static int to_logical(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    value=sub32(value,I32(dc,axis?BBK_DC_AT(bounds.top):BBK_DC_AT(bounds.left)));
    if(!D32(dc,BBK_DC_AT(map_mode)))return value;
    return add32(divide((unsigned)sub32(value,I32(dc,axis?BBK_DC_AT(viewport_y):BBK_DC_AT(viewport_x)))*D32(dc,axis?BBK_DC_AT(logical_height):BBK_DC_AT(logical_width)),D32(dc,axis?BBK_DC_AT(viewport_height):BBK_DC_AT(viewport_width))),I32(dc,axis?BBK_DC_AT(logical_y):BBK_DC_AT(logical_x)));
}
static void read_rect(Rect *to,const T_GUI_Rect *from)
{to->left=from->left;to->top=from->top;to->right=from->right;to->bottom=from->bottom;}
static void write_rect(T_GUI_Rect *to,const Rect *from)
{to->left=from->left;to->top=from->top;to->right=from->right;to->bottom=from->bottom;}

TEXT_FN(native_gui_text_FindByte)
const unsigned char *native_gui_text_FindByte(const unsigned char *text,unsigned bytes,int character)
{
    for(unsigned at=0;at<bytes;++at)if((int)(signed char)text[at]==character)return text+at;
    return 0;
}

TEXT_FN(native_gui_text_WordWidth)
int native_gui_text_WordWidth(volatile DC *dc,const unsigned char *text,int bytes,int *consumed)
{
    TextLogFont *font=draw_font(dc);TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    *consumed=0;if(!bytes)return 0;
    TextDevFont *device=single;
    if(multi){
        int first=multi->charset_ops->pos_first_char(text,bytes);
        if(first==0){device=multi;bytes=multi->charset_ops->len_first_substr(text,bytes);}
        else if(first>0)bytes=first;
    }
    T_GUI_WordInfo word={0};
    device->charset_ops->get_next_word(text,bytes,&word);
    int width=device->font_ops->get_str_width(font,device,text,word.len,I32(dc,BBK_DC_AT(character_extra)));
    *consumed=word.len;return width;
}

TEXT_FN(native_gui_text_FitLine)
int native_gui_text_FitLine(volatile DC *dc,const unsigned char *text,int bytes,int tab_width,int maximum,unsigned format,int *consumed)
{
    int tabs=0,width=0;*consumed=0;
    if(format&DRAW_SINGLELINE){*consumed=bytes;return 0;}
    TextLogFont *font=draw_font(dc);
    for(;;){
        if(bytes){
            unsigned character=*text;
            if(character==9){
                tabs=add32(tabs,1);
                if(format&DRAW_EXPANDTABS){width=add32(width,tab_width);native_gui_text_StartString(font);}
                else width=add32(width,native_gui_text_CharAdvance(font,font->sbc_devfont,text,1,0));
                ++text;bytes=sub32(bytes,1);continue;
            }
            if(character==10 || character==13){*consumed=add32(*consumed,1);break;}
            if(character==32){
                width=add32(width,native_gui_text_CharAdvance(font,font->sbc_devfont,text,1,0));
                *consumed=add32(*consumed,1);++text;bytes=sub32(bytes,1);continue;
            }
        }
        int word_bytes=0,word_width=native_gui_text_WordWidth(dc,text,bytes,&word_bytes);
        if(word_width<maximum && add32(width,word_width)>maximum && (format&DRAW_WORDBREAK))break;
        text+=word_bytes;bytes=sub32(bytes,word_bytes);*consumed=add32(*consumed,word_bytes);
        width=add32(width,word_width);if(!bytes)break;
    }
    if(format&DRAW_EXPANDTABS)return tabs;
    *consumed=add32(*consumed,tabs);return 0;
}

TEXT_FN(native_gui_text_RenderLine)
void native_gui_text_RenderLine(volatile DC *dc,const unsigned char *text,int bytes,int x,int y,const Rect *clip,unsigned format,int tab_width)
{
    /* The factory's expanded-tab position survives successive clip nodes. */
    int position=x;
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        Rect visible;
        if(!native_gui_IntersectRect(&visible,clip,&node->rect))continue;
        __typeof__(((GALPrefix*)0)->set_clipping) set_clip=native_gui_gal_output->set_clipping;
        set_clip((volatile GC*)dc->gc,visible.left,visible.top,sub32(visible.right,1),sub32(visible.bottom,1));
        if(format&DRAW_EXPANDTABS){
            const unsigned char *part=text,*end=text+bytes;int count=bytes;
            for(;;){
                int available=(int)(end-part);if(available<=0)break;
                unsigned search=(unsigned)(count<available?count:available);
                const unsigned char *tab=native_gui_text_FindByte(part,search,9);
                if(!tab)break;
                /* Factory computes part-tab here, suppressing the segment
                 * before a tab. Retain that visible quirk, while limiting
                 * later searches/output to the caller's declared bytes. */
                int before=(int)(part-tab);
                native_gui_text_DrawString(dc,position,y,part,before);
                count=sub32(count,add32(before,1));part=tab+1;position=add32(position,tab_width);
            }
            int available=(int)(end-part);
            if(count>available)count=available;
            if(count>0)native_gui_text_DrawString(dc,position,y,part,count);
        }else native_gui_text_DrawString(dc,x,y,text,bytes);
    }
}

TEXT_FN(native_gui_DrawTextEx)
int native_gui_DrawTextEx(int handle,const signed char *string,int bytes,T_GUI_Rect *output,int indent,unsigned format)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(unsigned)handle);
    if(bytes==-1)bytes=(int)native_runtime_strlen((unsigned)string);
    /* No layout was produced for an empty string. Avoid the factory's reads
     * of uninitialized last-line locals; this narrow case is audited apart. */
    if(!bytes)return 0;
    TextLogFont *font=draw_font(dc);
    int line_height=add32(add32(font->size,I32(dc,BBK_DC_AT(above_extra))),I32(dc,BBK_DC_AT(below_extra)));
    int tab_width=product(font->sbc_devfont->font_ops->get_ave_width(font,font->sbc_devfont),
                          format&DRAW_TABSTOP?(int)(format>>16):I32(dc,BBK_DC_AT(tab_stop)));
    Rect rectangle;read_rect(&rectangle,output);
    rectangle.left=to_screen(dc,rectangle.left,0);rectangle.top=to_screen(dc,rectangle.top,1);
    rectangle.right=to_screen(dc,rectangle.right,0);rectangle.bottom=to_screen(dc,rectangle.bottom,1);
    native_gui_NormalizeRect(&rectangle);
    int draw=1;
    if(handle && ((volatile DC*)(unsigned)handle)->flags==0x82 && !native_gui_internal_RefreshDCClip(dc,0))draw=0;
    if(format&DRAW_CALCRECT)draw=0;
    int line_y=rectangle.top,line_x=rectangle.left,line_width=0,lines=0;
    if(format&DRAW_SINGLELINE){
        if(format&DRAW_BOTTOM)line_y=sub32(rectangle.bottom,font->size);
        else if(format&DRAW_VCENTER)line_y=add32(rectangle.top,sub32(sub32(rectangle.bottom,rectangle.top),sub32(font->size,1))>>1);
    }
    const unsigned char *text=(const unsigned char*)string;
    while(bytes){
        int maximum=add32(sub32(rectangle.right,rectangle.left),1);
        if(!lines){
            maximum=sub32(maximum,indent);
            if(maximum<=0){line_y=add32(line_y,font->size);lines=1;continue;}
        }
        native_gui_text_StartString(font);
        int consumed=0,tabs=native_gui_text_FitLine(dc,text,bytes,tab_width,maximum,format,&consumed);
        TextExtent extent;native_gui_text_Measure(dc,font,text,consumed,&extent);
        line_width=add32(extent.width,product(tabs,tab_width));consumed=add32(consumed,tabs);
        int count=consumed;
        if((text[consumed-1]==10 || text[consumed-1]==13) && !(format&DRAW_SINGLELINE)){
            count=sub32(consumed,1);
            line_width=sub32(line_width,native_gui_text_CharAdvance(font,font->sbc_devfont,text+consumed-1,1,0));
        }
        if(format&DRAW_RIGHT)line_x=sub32(rectangle.right,line_width);
        else if(format&DRAW_CENTER)line_x=add32(rectangle.left,sub32(sub32(rectangle.right,rectangle.left),sub32(line_width,1))>>1);
        else line_x=rectangle.left;
        if(!lines)line_x=add32(line_x,indent);
        Rect painted={line_x,line_y,sub32(add32(line_x,line_width),1),sub32(add32(line_y,line_height),1)};
        native_gui_NormalizeRect(&painted);
        if(format&DRAW_CALCRECT){
            if(!lines)write_rect(output,&painted);
            else {Rect prior;read_rect(&prior,output);native_gui_GetBoundRect(&prior,&prior,&painted);write_rect(output,&prior);}
        }
        if(draw && line_width>0){
            Rect visible=painted;
            if(!(format&DRAW_NOCLIP))native_gui_IntersectRect(&visible,&painted,&rectangle);
            native_gui_text_RenderLine(dc,text,count,line_x,line_y,&visible,format,tab_width);
        }
        text+=consumed;bytes=sub32(bytes,consumed);line_y=add32(line_y,line_height);lines=add32(lines,1);
    }
    output->left=to_logical(dc,output->left,0);output->top=to_logical(dc,output->top,1);
    output->right=to_logical(dc,output->right,0);output->bottom=to_logical(dc,output->bottom,1);
    if(!(format&DRAW_CALCRECT)){
        I32(dc,BBK_DC_AT(text_x))=to_logical(dc,add32(line_x,line_width),0);
        I32(dc,BBK_DC_AT(text_y))=to_logical(dc,sub32(line_y,line_height),1);
    }
    return product(line_height,lines);
}
