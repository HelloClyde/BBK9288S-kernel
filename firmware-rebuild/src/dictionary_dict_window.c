/* SPDX-License-Identifier: Apache-2.0
 * 020528d6. Dictionary control, separate from the modal TextView window.
 * Hit table records and the scroll service have the same layout. The
 * pressed flag occupies a full word. Messages normally reach DefCtrlProc.
 */
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_dictview.h"
#include "native_gui_font_cell.h"

enum {
    DOWN_X=BBK_DICT_CONTROL_PEN(pen.down_x), DOWN_Y=BBK_DICT_CONTROL_PEN(pen.down_y), UP_X=BBK_DICT_CONTROL_PEN(pen.up_x), UP_Y=BBK_DICT_CONTROL_PEN(pen.up_y),
    MOVE_X=BBK_DICT_CONTROL_PEN(pen.move_x), MOVE_Y=BBK_DICT_CONTROL_PEN(pen.move_y),
    ACTIVE=BBK_DICT_CONTROL_PEN(pen.active), START_HIT=BBK_DICT_CONTROL_PEN(pen.start_hit), FIRST=BBK_DICT_CONTROL_PEN(pen.first),
    LAST=BBK_DICT_CONTROL_PEN(pen.last), CURRENT=BBK_DICT_CONTROL_PEN(pen.current), PREVIOUS=BBK_DICT_CONTROL_PEN(pen.previous),
    PRESSED=BBK_DICT_CONTROL_PEN(pressed), SELECTED=BBK_DICT_CONTROL_PEN(selected), ACCEPTED=BBK_DICT_TEXT_PEN(accepted)
};

static unsigned item(unsigned state,unsigned i){return BBK_DICT_PAGE_AT(state,tokens)+i*BBK_DICT_TOKEN_SIZE;}
static unsigned source(unsigned state,unsigned i){return TV_W(BBK_DICT_TOKEN_AT(item(state,i),source));}
static unsigned length(unsigned state,unsigned i){return TV_W(BBK_DICT_TOKEN_AT(item(state,i),length));}
static int inside(unsigned state,unsigned i,int x,int y)
{
    return native_gui_PtInRect((const volatile Rect *)BBK_DICT_TOKEN_AT(item(state,i),hit),x,y);
}

static void reverse(int window,unsigned state,unsigned i)
{
    native_gui_SetInstantPaint(1);
    unsigned p=item(state,i);
    int w=(int)(TV_W(BBK_DICT_TOKEN_AT(p,hit.right))-TV_W(BBK_DICT_TOKEN_AT(p,hit.left)));
    int h=(int)(TV_W(BBK_DICT_TOKEN_AT(p,hit.bottom))-TV_W(BBK_DICT_TOKEN_AT(p,hit.top)));
    int x=TV_I(BBK_DICT_TOKEN_AT(p,hit.left)),y=TV_I(BBK_DICT_TOKEN_AT(p,hit.top));
    native_gui_RectReverse(window,x,y,w,h);
    native_gui_SetInstantPaint(0);
}

static void release_font(unsigned addr)
{
    struct T_GUI_LogFont *font=TV_FONT(addr);
    if(font){
        native_gui_DestroyLogFont(font);
        TV_FONT(addr)=0;
    }
}

static void reset_range(void)
{
    TV_W(ACTIVE)=0;
    TV_W(FIRST)=0;
    TV_W(LAST)=0;
    TV_W(CURRENT)=0;
}

static void clear_selection(void)
{
    TV_W(PRESSED)=0;
    reset_range();
    TV_B(SELECTED)=0;
}

static void adjust_anchor(void)
{
    unsigned first=TV_W(FIRST);
    TV_W(FIRST)=first>TV_W(LAST) ? first-1 : first+1;
}

static void undo(int window)
{
    int x=TV_I(DOWN_X),y=TV_I(DOWN_Y);
    unsigned mark=TV_W(START_HIT);
    native_dictionary_DictViewReverse(window,TV_I(ACTIVE),TV_I(FIRST),TV_I(LAST),x,y,mark);
}

static void restart(unsigned state)
{
    TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=0;
    reset_range();
    TV_B(SELECTED)=0;
    TV_B(ACCEPTED)=0;
    TV_W(PRESSED)=0;
}

static void paint_text(int window)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_W(PRESSED)=0;
    TV_W(START_HIT)=0;
    reset_range();
    TV_B(SELECTED)=0;
    TV_H(BBK_DICT_PAGE_AT(state,token_count))=0;
    volatile DC *dc=native_gui_BeginPaint(window);
    if(!TV_W(DV_FONT))TV_FONT(DV_FONT)=native_gui_SetHdcFont((int)dc,4);
    native_gui_SelectFont((int)dc,TV_FONT(DV_FONT));
    native_dictionary_PaintDictView(window,(int)dc);
    T_GUI_ScrollInfo info; /* cbSize and nTrackPos are not written or used */
    info.fMask=7;
    info.nMax=TV_H(BBK_DICT_PAGE_AT(state,total_lines));
    info.nMin=0;
    unsigned page=TV_H(BBK_DICT_PAGE_AT(state,page_lines)),total=TV_H(BBK_DICT_PAGE_AT(state,total_lines));
    info.nPage=page<total ? page : total;
    info.nPos=TV_H(BBK_DICT_PAGE_AT(state,first_line));
    if(TV_H(BBK_DICT_PAGE_AT(state,total_lines))<=1){info.nMax=1;info.nPage=2;}
    native_gui_ShowScrollBar(window,2,1);
    native_gui_EnableScrollBar(window,2,TV_H(BBK_DICT_PAGE_AT(state,page_lines))<TV_H(BBK_DICT_PAGE_AT(state,total_lines)));
    native_gui_SetScrollInfo(window,2,&info,1);
    native_gui_EndPaint(window,dc);
}

static void remeasure(int window,unsigned state,volatile DC *dc)
{
    int lines,unused;
    native_dictionary_LayoutDictView(window,(int)dc,&lines,&unused);
    TV_H(BBK_DICT_PAGE_AT(state,total_lines))=(unsigned short)lines;
    TV_B(BBK_DICT_PAGE_AT(state,font_field))=TV_B(TV_W(DV_FONT)+56);
    native_gui_ReleaseDC(dc);
}

static void attach_text(int window,unsigned size,unsigned text)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_W(BBK_DICT_PAGE_AT(state,text))=text;
    TV_H(BBK_DICT_PAGE_AT(state,first_line))=0;
    TV_W(START_HIT)=0;
    clear_selection();
    TV_H(BBK_DICT_PAGE_AT(state,token_count))=0;
    volatile DC *dc=native_gui_GetClientDC(window);
    TV_W(ACTIVE)=0;
    if(TV_W(DV_FONT)){
        size=TV_W(TV_W(DV_FONT)+56);
        release_font(DV_FONT);
    }
    TV_FONT(DV_FONT)=native_gui_SetHdcFont((int)dc,size==12 ? 0 : size==24 ? 8 : 4);
    remeasure(window,state,dc);
    Rect client;
    native_gui_GetClientRect(window,(unsigned *)&client);
    native_gui_InvalidateRect(window,&client,1);
}

static void cycle_font(int window)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    volatile DC *dc=native_gui_GetClientDC(window);
    TV_B(DV_REPOSITION)=1;
    unsigned font=TV_W(DV_FONT),size=TV_W(GUI_FONT_SIZE_ADDR(font));
    if(size==12 || size==16 || size==24){
        native_gui_DestroyLogFont((struct T_GUI_LogFont *)font);
        TV_FONT(DV_FONT)=native_gui_SetHdcFont((int)dc,size==12 ? 4 : size==16 ? 8 : 0);
    }
    remeasure(window,state,dc);
    TV_W(PRESSED)=0;
    native_gui_InvalidateRect(window,0,1);
}

static int scroll(int window,unsigned code,int requested)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    switch(code){
    case 1:case 2:
        native_dictionary_DictViewScroll(window,(int)code,1);
        break;
    case 5:case 6:
        native_dictionary_DictViewScroll(window,(int)code-4,TV_H(BBK_DICT_PAGE_AT(state,page_lines)));
        break;
    case 10:{
        int current;
        native_gui_GetScrollPos(window,2,&current);
        int limit=TV_H(BBK_DICT_PAGE_AT(state,total_lines))-TV_H(BBK_DICT_PAGE_AT(state,page_lines));
        int target=limit>requested ? requested : limit;
        if(current>target)native_dictionary_DictViewScroll(window,1,(unsigned)current-target);
        else native_dictionary_DictViewScroll(window,2,(unsigned)target-current);
        break;
    }
    case 11:return 1;
    }
    return 0;
}

static int letter(unsigned c){return c-'a'<=25 || c-'A'<=25;}
static int delimiter(unsigned c){return c<0x80 && !letter(c) && c-'0'>9;}
static int punctuation(unsigned p)
{
    unsigned c=TV_B(p);
    if(c-0xa8<=1 && TV_B(p+1)-0x40u<=97)return 1;
    return c-0xa1<=8 && TV_B(p+1)-0xa1u<=93;
}

/* Trim one separator and optional tab. DictView leaves the source pointer
 * in the selection state intact, adjusting just the unsigned byte count. */
static unsigned trim(unsigned state)
{
    unsigned begin=TV_W(BBK_DICT_PAGE_AT(state,selected)),skip=0;
    if(delimiter(TV_B(begin)))skip=1;
    else if(punctuation(begin))skip=2;
    if(skip){
        if(TV_B(begin+skip)==9)++skip;
        begin+=skip;
    }else if(!TV_W(START_HIT)){
        unsigned end=begin+TV_W(BBK_DICT_PAGE_AT(state,selected_bytes));
        if(delimiter(TV_B(end-1)))skip=1;
        else if(punctuation(end-2))skip=2;
        if(skip && TV_B(end-skip-1)==9)++skip;
    }
    if(skip){
        TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))-=skip;
        if(TV_I(BBK_DICT_PAGE_AT(state,selected_bytes))<0)TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=0;
    }
    return begin;
}

/* The native 400-byte pair of scratch buffers has a fixed input domain.
 * Oversized selections, like overlong tokens, remain outside that domain. */
static void lookup(int window,unsigned state,char *temp,unsigned saved_kind)
{
    unsigned char word[400];
    native_runtime_memset((unsigned)word,0,sizeof word);
    unsigned begin=trim(state);
    native_runtime_strncpy((unsigned)word,begin,TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)));
    if(word[0]==255 && TV_I(BBK_DICT_PAGE_AT(state,selected_bytes))<=6){
        native_gui_SendMessage(native_gui_GetParent(window),0x80e,0,word[2]);
        return;
    }
    TV_B(ACCEPTED)=1;
    if(word[0]==13){
        saved_kind=(unsigned)temp;
        native_runtime_strncpy((unsigned)temp,(unsigned)word+1,native_runtime_strlen((unsigned)word)-1);
        native_runtime_memset((unsigned)word,0,sizeof word);
        native_runtime_strcpy((unsigned)word,(unsigned)temp);
    }
    native_gui_SendNotifyMessage(native_gui_GetParent(window),0x83b,0,1);
    unsigned parent=native_gui_GetParent(window);
    native_dictionary_OpenDictSelection_body((int)parent,(const char *)word,TV_B(BBK_DICT_PAGE_AT(state,family)),saved_kind);
    native_gui_SendNotifyMessage(native_gui_GetParent(window),0x83b,0,0);
    restart(state);
}

static int key_down(int window,unsigned wp)
{
    unsigned key=(unsigned short)wp,state;
    switch(key){
    case 0x67:case 0x6c:
        state=native_gui_GetWindowAdditionalData(window);
        if(key==0x6c || TV_H(BBK_DICT_PAGE_AT(state,first_line)))native_dictionary_DictViewScroll(window,key==0x67 ? 1 : 2,1);
        break;
    case 0x68:case 0x6d:
        state=native_gui_GetWindowAdditionalData(window);
        native_dictionary_DictViewScroll(window,key==0x68 ? 1 : 2,TV_H(BBK_DICT_PAGE_AT(state,page_lines)));
        break;
    case 0x69:case 0x6a:
        state=native_gui_GetWindowAdditionalData(window);
        if(TV_H(BBK_DICT_PAGE_AT(state,page_lines))==1)native_dictionary_DictViewScroll(window,key==0x69 ? 1 : 2,1);
        break;
    case 1:
        state=native_gui_GetWindowAdditionalData(window);
        if(TV_W(ACTIVE) && TV_B(SELECTED)){
            if(!TV_W(START_HIT))adjust_anchor();
            undo(window);
            clear_selection();
            return 1;
        }
        if(TV_W(BBK_DICT_PAGE_AT(state,cursor))==2){
            TV_W(BBK_DICT_PAGE_AT(state,cursor))=0;
            native_launcher_visibility(1,0);
            TV_W(DV_OWNER)=native_gui_GetParent(window);
            native_dictionary_SetDesktopLayout(0);
            native_gui_MoveWindow(TV_I(DV_OWNER),0,0,TV_I(BBK_SCREEN_WIDTH_ADDR),TV_I(BBK_SCREEN_HEIGHT_ADDR),1);
            Rect client;
            native_gui_GetClientRect(TV_W(DV_OWNER),(unsigned *)&client);
            native_gui_MoveWindow(window,0,0,client.right,client.bottom,1);
            native_gui_SendMessage(window,0x80a,TV_W(TV_W(TV_MAIN_FONT)+56),TV_W(BBK_DICT_PAGE_AT(state,text)));
        }
        break;
    case 28:{
        char temp[400];
        native_runtime_memset((unsigned)temp,0,sizeof temp);
        state=native_gui_GetWindowAdditionalData(window);
        if(TV_B(SELECTED))lookup(window,state,temp,0);
        break;
    }
    }
    return 0;
}

/* The successful hit leaves its one-based index in R1 for lookup. */
static unsigned selected_point(unsigned state,int x,int y)
{
    unsigned low=TV_W(FIRST),high=TV_W(LAST);
    if(low>high){unsigned tmp=low;low=high;high=tmp;}
    for(unsigned i=low;i<=high;++i)
        if(inside(state,i,x,y))return length(state,i) ? i+1 : 0;
    return 0;
}

static void pen_down(int window,unsigned lp)
{
    char temp[400];
    native_runtime_memset((unsigned)temp,0,sizeof temp);
    unsigned state=native_gui_GetWindowAdditionalData(window);
    if(TV_B(BBK_DICT_PAGE_AT(state,selection_enabled))!=1)return;
    int x=(short)lp,y=(short)(lp>>16);
    if(TV_W(PRESSED)){
        unsigned selected=TV_B(SELECTED);
        if(selected){
            if(!TV_W(START_HIT))adjust_anchor();
            unsigned hit=selected_point(state,x,y);
            if(hit){
                lookup(window,state,temp,hit);
                return;
            }
        }
        if(selected || TV_W(START_HIT)){
            undo(window);
            restart(state);
        }
    }
    TV_W(PRESSED)=1;
    TV_W(DOWN_X)=x;
    TV_W(DOWN_Y)=y;
    for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
        if(!inside(state,i,x,y))continue;
        unsigned char pair[3];
        native_runtime_memset((unsigned)pair,0,3);
        TV_W(FIRST)=i;
        native_runtime_strncpy((unsigned)pair,source(state,i),2);
        if(delimiter(pair[0]) || punctuation((unsigned)pair)){
            TV_W(START_HIT)=0;
            TV_B(SELECTED)=0;
        }else if(length(state,TV_W(FIRST))){
            reverse(window,state,TV_W(FIRST));
            TV_W(START_HIT)=1;
            TV_B(SELECTED)=1;
        }
        break;
    }
    if(!TV_W(FIRST) && !inside(state,0,x,y))TV_W(FIRST)=TV_H(BBK_DICT_PAGE_AT(state,token_count));
    unsigned first=TV_W(FIRST);
    TV_W(PREVIOUS)=first;
    if(TV_B(BBK_DICT_PAGE_AT(state,selection_enabled))==1 && TV_W(PRESSED)){
        TV_W(LAST)=first;
        TV_W(ACTIVE)=1;
    }
}

/* Only invert the difference between the old and the new range. Crossing
 * the anchor requires changing the old endpoint before the middle run. */
static void drag_delta(int window,unsigned state)
{
    unsigned old=TV_W(PREVIOUS),now=TV_W(CURRENT),anchor=TV_W(FIRST);
    if(now==old)return;
    if(now>anchor){
        if(old<=now){
            if(old<anchor && length(state,old))reverse(window,state,old);
            for(unsigned i=TV_W(PREVIOUS)+1;i<TV_W(CURRENT)+1;++i)
                if(length(state,i) && i!=TV_W(FIRST))reverse(window,state,i);
        }else{
            for(unsigned i=TV_W(CURRENT)+1;i<TV_W(PREVIOUS)+1;++i)
                if(length(state,i) && i!=TV_W(FIRST))reverse(window,state,i);
        }
    }else if(now==anchor){
        for(unsigned i=old;i>TV_W(FIRST);--i)
            if(length(state,i))reverse(window,state,i);
        for(unsigned i=TV_W(PREVIOUS);i<TV_W(FIRST);++i)
            if(length(state,i))reverse(window,state,i);
    }else if(now<=old){
        if(old>anchor && length(state,old))reverse(window,state,old);
        for(unsigned i=TV_W(CURRENT);i<TV_W(PREVIOUS);++i)
            if(length(state,i) && i!=TV_W(FIRST))reverse(window,state,i);
    }else{
        for(unsigned i=TV_W(PREVIOUS);i<TV_W(CURRENT);++i)
            if(length(state,i) && i!=TV_W(FIRST))reverse(window,state,i);
    }
    TV_W(PREVIOUS)=TV_W(CURRENT);
}

/* Hit records store a pointer into the source, a length, then a rectangle.
 * Empty end-of-line records are skipped at the ends of a range. The two
 * drag directions do not use identical punctuation rules in the ROM. */
static void select_text(unsigned state)
{
    unsigned first=TV_W(FIRST),last=TV_W(LAST);
    int backward=last<first;
    unsigned low=backward ? last : first, high=backward ? first : last;
    TV_B(BBK_DICT_PAGE_AT(state,family))=0;
    if(!length(state,low))++low;
    unsigned begin=source(state,low);
    TV_W(BBK_DICT_PAGE_AT(state,selected))=begin;
    if(!length(state,high))--high;
    unsigned size=source(state,high)+length(state,high)-begin;
    TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=size;
    if(backward && !size && first!=last){
        size=length(state,last);
        TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=size;
    }
    unsigned offset=0;
    do{
        unsigned cursor=begin+offset;
        unsigned c=TV_B(cursor);
        if(letter(c)){TV_B(BBK_DICT_PAGE_AT(state,family))=1;break;}
        if(c==255){
            TV_B(BBK_DICT_PAGE_AT(state,family))=3;
            if((int)size>4)TV_B(BBK_DICT_PAGE_AT(state,family))=2;
            break;
        }
        if(c>128){
            if(backward || !punctuation(cursor)){TV_B(BBK_DICT_PAGE_AT(state,family))=2;break;}
            offset+=2;
        }else ++offset;
    }while((int)offset<(int)size);
    if(!TV_B(BBK_DICT_PAGE_AT(state,family)) && TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)))TV_B(BBK_DICT_PAGE_AT(state,family))=1;
}

static void pen_move(int window,unsigned lp)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    if(TV_B(ACCEPTED)==1)return;
    if(TV_B(BBK_DICT_PAGE_AT(state,selection_enabled))==1 && TV_W(PRESSED)){
        int x=(short)lp,y=(short)(lp>>16);
        TV_W(ACTIVE)=1;
        TV_W(MOVE_X)=x;
        TV_W(MOVE_Y)=y;
        for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
            if(inside(state,i,x,y)){TV_W(CURRENT)=i;break;}
        }
        if(!TV_W(CURRENT) && !inside(state,0,x,y))TV_W(CURRENT)=TV_W(PREVIOUS);
        drag_delta(window,state);
    }
    state=native_gui_GetWindowAdditionalData(window);
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)) || !TV_W(PRESSED))return;
    unsigned prev=TV_W(PREVIOUS);
    if(prev==TV_W(FIRST) && (!length(state,prev) || !TV_W(START_HIT)))return;
    TV_W(ACTIVE)=1;
    TV_W(LAST)=TV_W(PREVIOUS);
    select_text(state);
    if(TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)) && TV_W(PRESSED))TV_B(SELECTED)=1;
}

static void clear_endpoints(void)
{
    TV_B(SELECTED)=0;
    TV_W(FIRST)=0;
    TV_W(LAST)=0;
    TV_W(CURRENT)=0;
    TV_W(PRESSED)=0;
}

static int pen_up(int window,unsigned lp)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)) || !TV_W(PRESSED))return 0;
    if(TV_B(ACCEPTED)==1){TV_B(ACCEPTED)=0;return 0;}
    TV_W(ACTIVE)=1;
    TV_W(UP_X)=(short)lp;
    TV_W(UP_Y)=(short)(lp>>16);
    for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
        if(inside(state,i,TV_I(UP_X),TV_I(UP_Y))){
            TV_W(LAST)=i;
            break;
        }
    }
    if(!TV_W(LAST) && !inside(state,0,TV_I(UP_X),TV_I(UP_Y)))TV_W(LAST)=TV_H(BBK_DICT_PAGE_AT(state,token_count));
    if(TV_W(LAST)==TV_W(FIRST)){
        if(!length(state,TV_W(LAST))){
            clear_endpoints();
            return 1;
        }
        if(!TV_W(START_HIT)){
            clear_endpoints();
            return 0;
        }
    }
    select_text(state);
    if(!TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)) || !TV_W(PRESSED))clear_endpoints();
    else if(TV_W(START_HIT))TV_B(SELECTED)=1;
    return 0;
}

DICT_FN(native_dictionary_DictViewProc)
int native_dictionary_DictViewProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:
        TV_B(ACCEPTED)=0;
        native_dictionary_DictViewAllocate(window);
        break;
    case 0x43:
        if(scroll(window,wp,(int)lp))return 0;
        break;
    case 0xb1:
        paint_text(window);
        break;
    case 0x80a:
        attach_text(window,wp,lp);
        break;
    case 0x80b:{
        unsigned state=native_gui_GetWindowAdditionalData(window);
        TV_B(BBK_DICT_PAGE_AT(state,selection_enabled))=0;
        TV_W(BBK_DICT_PAGE_AT(state,cursor))=2;
        break;
    }
    case 0x80c:
        cycle_font(window);
        break;
    case 0x10:
        if(key_down(window,wp))return 0;
        break;
    case 1:
        pen_down(window,lp);
        break;
    case 4:
        pen_move(window,lp);
        break;
    case 2:
        if(pen_up(window,lp))return 0;
        break;
    case 0x64:
        release_font(DV_FONT);
        native_dictionary_DictViewRelease(window);
        break;
    }
    return native_gui_DefaultControlProc(window,message,wp,lp);
}
