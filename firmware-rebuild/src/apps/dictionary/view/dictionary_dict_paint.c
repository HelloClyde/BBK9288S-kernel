/* SPDX-License-Identifier: Apache-2.0
 * 02050b78. Shares the TextView token geometry, but holds a private
 * font and toggles the alternate face by size even for skipped rows.
 */
#include "native_dictionary_page_ram.h"
#include "native_dictionary_dictview.h"
#include "native_gui_font_cell.h"

typedef struct {
    unsigned top,line,x,y,font,height,width,cursor,start;
    int dc;
    unsigned visible,alternate;
} Page;

static void show_page(Page *p,unsigned state)
{
    if(p->line>=p->top && !p->visible){
        p->visible=1;
        p->start=p->cursor;
        TV_W(BBK_DICT_PAGE_AT(state,visible_text))=p->cursor;
        p->x=0;p->y=0;
    }
}

static void token(Page *p,unsigned state,unsigned source,unsigned len,
                  unsigned right,unsigned bottom,int advance)
{
    unsigned row=BBK_DICT_PAGE_AT(state,tokens)+BBK_DICT_TOKEN_SIZE*TV_H(BBK_DICT_PAGE_AT(state,token_count));
    TV_W(BBK_DICT_TOKEN_AT(row,source))=source;
    TV_W(BBK_DICT_TOKEN_AT(row,length))=len;
    TV_W(BBK_DICT_TOKEN_AT(row,hit.left))=p->x;
    TV_W(BBK_DICT_TOKEN_AT(row,hit.top))=p->y;
    TV_W(BBK_DICT_TOKEN_AT(row,hit.right))=right;
    TV_W(BBK_DICT_TOKEN_AT(row,hit.bottom))=bottom;
    if(advance)++TV_H(BBK_DICT_PAGE_AT(state,token_count));
}

static void line_break(Page *p,unsigned state)
{
    ++p->line;
    if(p->visible && p->line!=p->top+TV_H(BBK_DICT_PAGE_AT(state,page_lines)))
        token(p,state,p->cursor-1,0,p->width,p->y+p->font,1);
    p->x=0;p->y+=p->font;
    show_page(p,state);
}

static unsigned measure(Page *p,const signed char *s,unsigned len)
{
    T_GUI_Extent size;
    native_gui_GetTextExtent(p->dc,s,(int)len,&size);
    return (unsigned)size.cx;
}

static void paint(Page *p,const signed char *s,unsigned len)
{
    native_gui_TextOutLen(p->dc,(int)p->x,(int)p->y,s,(int)len);
}

static int below_bottom(Page *p)
{return p->y+p->font>p->height && p->visible;}

static void long_word(Page *p,unsigned state,unsigned pixels,unsigned len)
{
    if(p->visible)token(p,state,p->cursor-1,0,p->x,p->y,1);
    if(p->x){
        ++p->line;
        p->x=0;
        p->y+=p->font;
    }
    if(below_bottom(p))return;
    show_page(p,state);
    while(pixels>=p->width){
        if(p->visible){
            unsigned cols=native_runtime_signed_divide(p->width,p->font>>1);
            paint(p,(const signed char *)p->cursor,cols);
            pixels=measure(p,(const signed char *)p->cursor,cols);
            token(p,state,p->cursor,cols,p->x+pixels,p->y+p->font,1);
        }
        ++p->line;
        p->x=0;
        p->y+=p->font;
        p->cursor+=native_runtime_signed_divide(p->width,p->font>>1);
        len-=native_runtime_signed_divide(p->width,p->font>>1);
        show_page(p,state);
        if((int)len<=0)return;
        pixels=measure(p,(const signed char *)p->cursor,len);
        if(below_bottom(p))return;
    }
    if((int)len>0 && p->visible){
        paint(p,(const signed char *)p->cursor,len);
        token(p,state,p->cursor,len,p->x+pixels,p->y+p->font,1);
        p->x=pixels;
        p->cursor+=len;
    }
}

static void text_token(Page *p,int window,unsigned char ch)
{
    signed char word[212];
    unsigned count,consumed,symbol=0;
    const signed char *text;
    unsigned state;
    if(ch==255){
        unsigned index=TV_B(p->cursor+1)&7;
        if(index)--index;
        state=native_gui_GetWindowAdditionalData(window);
        symbol=TV_W(BBK_DICT_PAGE_AT(state,symbol_table))+index*20;
        (void)TV_B(symbol+9);
        text=(const signed char *)TV_W(symbol+4);
        count=TV_B(symbol+8);
        consumed=4;
    }else{
        state=native_gui_GetWindowAdditionalData(window);
        text=word;
        word[0]=(signed char)ch;
        if(ch>=128){
            word[1]=(signed char)TV_B(p->cursor+1);
            count=2;
        }else{
            count=0;
            for(;;++count){
                unsigned c=TV_B(p->cursor+count);
                if(c-'a'>25u && c-'A'>25u)break;
            }
            if(count){
                for(unsigned i=0;i<count;++i)word[i]=(signed char)TV_B(p->cursor+i);
            }else count=1;
        }
        word[count]=0;
        consumed=count;
    }
    unsigned pixels=measure(p,text,count);
    if(p->x+pixels>p->width){
        if(ch<128 && pixels>p->width)long_word(p,state,pixels,count);
        else line_break(p,state);
        return;
    }
    if(p->visible){
        token(p,state,p->cursor,ch==255 ? TV_B(symbol+8) : count,p->x+pixels,p->y+p->font,1);
        if(ch==255){
            count=TV_B(symbol+8);
            text=(const signed char *)TV_W(symbol+4);
        }
        paint(p,text,count);
    }
    p->x+=pixels;
    p->cursor+=consumed;
}

static void select_font(Page *p)
{
    unsigned font=TV_W(DV_FONT);
    unsigned size=TV_W(GUI_FONT_SIZE_ADDR(font));
    p->alternate=!p->alternate;
    if(size==12 || size==16 || size==24){
        unsigned face=size==12 ? 0 : size==16 ? 4 : 8;
        native_gui_DestroyLogFont((struct T_GUI_LogFont *)font);
        TV_FONT(DV_FONT)=native_gui_SetHdcFont(p->dc,(unsigned char)(face+p->alternate));
    }
}

DICT_FN(native_dictionary_PaintDictView)
void native_dictionary_PaintDictView(int window,int dc)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    if(!TV_W(BBK_DICT_PAGE_AT(state,text)))return;
    unsigned font=TV_W(DV_FONT);
    if(font){
        unsigned size=TV_W(GUI_FONT_SIZE_ADDR(font));
        if(size==12 || size==16 || size==24){
            native_gui_DestroyLogFont((struct T_GUI_LogFont *)font);
            TV_FONT(DV_FONT)=native_gui_SetHdcFont(dc,size==12 ? 0 : size==16 ? 4 : 8);
        }
    }
    Page p;
    p.dc=dc;
    p.alternate=0;p.line=0;p.x=0;p.y=0;
    p.cursor=TV_W(BBK_DICT_PAGE_AT(state,text));
    p.start=TV_W(BBK_DICT_PAGE_AT(state,text));
    if(TV_H(BBK_DICT_PAGE_AT(state,total_lines))<=TV_H(BBK_DICT_PAGE_AT(state,page_lines)))TV_H(BBK_DICT_PAGE_AT(state,first_line))=0;
    p.top=TV_H(BBK_DICT_PAGE_AT(state,first_line));
    Rect client;
    native_gui_GetClientRect(window,(unsigned *)&client);
    p.font=native_gui_FontHeight(dc);
    p.height=(unsigned)client.bottom-client.top+1;
    p.width=(unsigned)client.right-client.left+1;
    TV_H(BBK_DICT_PAGE_AT(state,page_lines))=(unsigned short)native_runtime_signed_divide(p.height,p.font);
    if(!p.top){
        p.visible=1;
        TV_W(BBK_DICT_PAGE_AT(state,visible_text))=p.start;
    }else{
        p.line=p.top;
        while(TV_W(BBK_DICT_PAGE_AT(state,line_offsets)+p.line*4)==~0u)--p.line;
        p.visible=p.line==p.top;
        p.cursor+=TV_W(BBK_DICT_PAGE_AT(state,line_offsets)+p.line*4);
        if(p.visible)TV_W(BBK_DICT_PAGE_AT(state,visible_text))=p.cursor;
    }
    native_runtime_memset(BBK_DICT_PAGE_AT(state,tokens),0,BBK_DICT_TOKEN_TABLE_SIZE);
    for(unsigned char ch;(ch=TV_B(p.cursor))!=0;){
        if(ch==9){
            select_font(&p);
            ++p.cursor;
        }else if(ch==13){
            if(p.cursor>p.start && TV_B(p.cursor-1)!=13){
                ++p.line;
                if(p.x<=p.width && p.line!=p.top+TV_H(BBK_DICT_PAGE_AT(state,page_lines)) && p.visible)
                    token(&p,state,p.cursor-1,0,p.width,p.y+p.font,1);
                p.x=0;
                p.y+=p.font;
            }
            ++p.cursor;
        }else text_token(&p,window,ch);
        if(below_bottom(&p))break;
        show_page(&p,state);
    }
    /* Non-counted end marker following the visible hit-test rectangles. */
    token(&p,state,p.cursor-1,0,p.x,p.y,0);
}

