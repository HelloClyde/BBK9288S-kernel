/* SPDX-License-Identifier: Apache-2.0
 * 02054910. Dictionary text window, including stylus selection and
 * the original hand-off to RunTextModal. The word preview uses a hosted
 * window, not the main text window's scroll or font state.
 */
#include "native_dictionary_view_scroll.h"
#include "native_ime_modes.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_resource_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_textview.h"
#include "native_recovered_calls.h"

void native_dictionary_LayoutTextView_body(int,int,int *,int *,unsigned);

enum {
    DOWN_X=BBK_DICT_TEXT_PEN(pen.down_x), DOWN_Y=BBK_DICT_TEXT_PEN(pen.down_y), UP_X=BBK_DICT_TEXT_PEN(pen.up_x), UP_Y=BBK_DICT_TEXT_PEN(pen.up_y),
    MOVE_X=BBK_DICT_TEXT_PEN(pen.move_x), MOVE_Y=BBK_DICT_TEXT_PEN(pen.move_y),
    ACTIVE=BBK_DICT_TEXT_PEN(pen.active), START_HIT=BBK_DICT_TEXT_PEN(pen.start_hit), FIRST=BBK_DICT_TEXT_PEN(pen.first),
    LAST=BBK_DICT_TEXT_PEN(pen.last), CURRENT=BBK_DICT_TEXT_PEN(pen.current), PREVIOUS=BBK_DICT_TEXT_PEN(pen.previous),
    PRESSED=BBK_DICT_TEXT_PEN(pressed), SELECTED=BBK_DICT_TEXT_PEN(selected), ACCEPTED=BBK_DICT_TEXT_PEN(accepted),
    SKIP_PAINT=BBK_DICT_TEXT_RAM(skip_paint), TWO_WORDS=BBK_DICT_TEXT_RAM(two_words), MODAL_DONE=BBK_DICT_TEXT_RAM(modal_done),
    ENTER_READY=BBK_DICT_TEXT_RAM(enter_ready)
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

static void remember(int message,unsigned wp,unsigned lp)
{
    TV_W(BBK_DICT_MODAL(message))=message;
    TV_W(BBK_DICT_MODAL(wp))=wp;
    TV_W(BBK_DICT_MODAL(lp))=lp;
}

static void copy_state(unsigned state)
{
    native_runtime_memcpy(TV_W(TV_VIEW),state,BBK_DICT_PAGE_SIZE);
}

static void release_snapshot(void)
{
    unsigned p=TV_W(TV_SNAPSHOT);
    if(p){
        native_runtime_free(p);
        TV_W(TV_SNAPSHOT)=0;
    }
}

static void capture(void)
{
    release_snapshot();
    TV_W(TV_SNAPSHOT)=native_dictionary_AllocateSnapshot();
}

static void release_font(unsigned addr)
{
    struct T_GUI_LogFont *font=TV_FONT(addr);
    if(font){
        native_gui_DestroyLogFont(font);
        TV_FONT(addr)=0;
    }
}

static void drop_preview(int window,unsigned refresh)
{
    if(TV_W(TV_POPUP)){
        release_font(TV_POPUP_FONT);
        native_gui_DestroyMainWindow(TV_W(TV_POPUP));
        native_gui_MainWindowCleanup(TV_W(TV_POPUP));
        if(refresh)native_gui_UpdateWindow(window,1);
        TV_W(TV_POPUP)=0;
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
    TV_B(PRESSED)=0;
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

static void primary_font(int dc)
{
    release_font(TV_MAIN_FONT);
    TV_FONT(TV_MAIN_FONT)=native_gui_SetHdcFont(dc,TV_B(BBK_DICT_SPEECH_ROM(font_indices)+2u*TV_B(BBK_DICT_TEXT_RAM(face))));
}

static void paint_text(int window)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_B(PRESSED)=0;
    TV_W(START_HIT)=0;
    reset_range();
    TV_B(SELECTED)=0;
    TV_H(BBK_DICT_PAGE_AT(state,token_count))=0;
    volatile DC *dc=native_gui_BeginPaint(window);
    primary_font((int)dc);
    native_dictionary_PaintTextView(window,(int)dc);
    T_GUI_ScrollInfo info;
    dictionary_scroll_info(&info,state);
    native_gui_EnableScrollBar(window,BBK_SB_VERT,TV_H(BBK_DICT_PAGE_AT(state,page_lines))<TV_H(BBK_DICT_PAGE_AT(state,total_lines)));
    native_gui_SetScrollInfo(window,BBK_SB_VERT,&info,1);
    native_gui_EndPaint(window,dc);
}

static void attach_text(int window,unsigned text)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_W(BBK_DICT_PAGE_AT(state,text))=text;
    TV_W(BBK_DICT_PAGE_AT(state,symbol_table))=BBK_DICT_CONFIG_ROM(symbols[0]);
    volatile DC *dc=native_gui_GetClientDC(window);
    TV_W(START_HIT)=0;
    clear_selection();
    TV_H(BBK_DICT_PAGE_AT(state,token_count))=0;
    primary_font((int)dc);
    if(TV_B(SKIP_PAINT)==1)TV_B(SKIP_PAINT)=0;
    else if(!TV_H(BBK_DICT_PAGE_AT(state,first_line))){
        native_dictionary_PaintTextView(window,(int)dc);
        native_gui_ShowScrollBar(window,BBK_SB_VERT,0);
        native_gui_MemToScreen(0,0,0,0);
        native_gui_ShowScrollBar(window,BBK_SB_VERT,1);
    }
    /* Only lines escapes this scope. The legacy extra output depends on a
     * private incoming stack word. Give its local sink a defined seed
     * without reading storage below the current stack pointer. */
    int lines,extra;
    native_dictionary_LayoutTextView_body(window,(int)dc,&lines,&extra,0u);
    native_dictionary_OpenTextIme(window);
    TV_H(BBK_DICT_PAGE_AT(state,total_lines))=(unsigned short)lines;
    native_gui_ReleaseDC(dc);
}

static int scroll(int window,unsigned code,int requested)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    drop_preview(window,1);
    if(native_gui_GetCurIme()!=BIM_IME_GUAN)native_gui_SetCurIme(BIM_IME_GUAN);
    return dictionary_scroll_request(window,state,code,requested);
}

static int letter(unsigned c){return c-'a'<=25 || c-'A'<=25;}
static int delimiter(unsigned c){return c<0x80 && !letter(c) && c-'0'>9;}
static int punctuation(unsigned p)
{
    unsigned c=TV_B(p);
    if(c-0xa8<=1 && TV_B(p+1)-0x40u<=97)return 1;
    return c-0xa1<=8 && TV_B(p+1)-0xa1u<=93;
}

/* Only one edge is trimmed. The factory skips the tail altogether when
 * it removed a leading separator, or the first token was itself a hit. */
static void trim_selection(unsigned state)
{
    unsigned begin=TV_W(BBK_DICT_PAGE_AT(state,selected)),skip=0;
    if(delimiter(TV_B(begin)))skip=1;
    else if(punctuation(begin))skip=2;
    if(skip){
        if(TV_B(begin+skip)==9)++skip;
        TV_W(BBK_DICT_PAGE_AT(state,selected))=begin+skip;
        TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))-=skip;
    }else if(TV_W(START_HIT))return;
    else{
        unsigned end=begin+TV_W(BBK_DICT_PAGE_AT(state,selected_bytes));
        if(delimiter(TV_B(end-1)))skip=1;
        else if(punctuation(end-2))skip=2;
        if(skip){
            if(TV_B(end-skip-1)==9)++skip;
            TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))-=skip;
        }
    }
    if(TV_I(BBK_DICT_PAGE_AT(state,selected_bytes))<0)TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=0;
}

static void finish(int window,int message,unsigned wp,unsigned lp,unsigned state)
{
    copy_state(state);
    remember(message,wp,lp);
    TV_B(MODAL_DONE)=1;
    native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
}

static void key_down(int window,unsigned wp,unsigned lp)
{
    unsigned key=(unsigned short)wp;
    if(key==BBK_SCANCODE_BACKSPACE)return;
    if(key!=BBK_SCANCODE_CURSORBLOCKLEFT && key!=BBK_SCANCODE_CURSORBLOCKRIGHT)drop_preview(window,1);
    int ime=native_gui_GetCurIme();
    unsigned state;
    switch(key){
    case BBK_SCANCODE_CURSORBLOCKUP:case BBK_SCANCODE_CURSORBLOCKDOWN:
        state=native_gui_GetWindowAdditionalData(window);
        if(ime!=BIM_IME_GUAN)native_gui_SetCurIme(BIM_IME_GUAN);
        if(key==BBK_SCANCODE_CURSORBLOCKDOWN || TV_H(BBK_DICT_PAGE_AT(state,first_line)))native_dictionary_DictViewScroll(window,key==BBK_SCANCODE_CURSORBLOCKUP ? BBK_SB_LINEUP : BBK_SB_LINEDOWN,1);
        break;
    case BBK_SCANCODE_PAGEUP:case BBK_SCANCODE_PAGEDOWN:
        state=native_gui_GetWindowAdditionalData(window);
        native_dictionary_DictViewScroll(window,key==BBK_SCANCODE_PAGEUP ? BBK_SB_LINEUP : BBK_SB_LINEDOWN,TV_H(BBK_DICT_PAGE_AT(state,page_lines)));
        break;
    case BBK_SCANCODE_CURSORBLOCKLEFT:case BBK_SCANCODE_CURSORBLOCKRIGHT:
        state=native_gui_GetWindowAdditionalData(window);
        if(TV_H(BBK_DICT_PAGE_AT(state,page_lines))==1)native_dictionary_DictViewScroll(window,key==BBK_SCANCODE_CURSORBLOCKLEFT ? BBK_SB_LINEUP : BBK_SB_LINEDOWN,1);
        else{
            remember(BBK_MSG_KEYDOWN,wp,lp);
            TV_B(MODAL_DONE)=1;
            if(!TV_W(TV_POPUP))capture();
            copy_state(state);
            native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
        }
        drop_preview(window,0);
        break;
    case BBK_SCANCODE_ESCAPE:
        if(TV_W(ACTIVE) && TV_B(SELECTED)){
            if(!TV_W(START_HIT))adjust_anchor();
            undo(window);
            clear_selection();
            return;
        }
        state=native_gui_GetWindowAdditionalData(window);
        capture();
        remember(BBK_MSG_KEYDOWN,wp,lp);
        copy_state(state);
        native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_SCANCODE_ENTER:
        if(TV_B(ENTER_READY) && TV_W(ACTIVE) && TV_B(SELECTED)){
            state=native_gui_GetWindowAdditionalData(window);
            trim_selection(state);
            finish(window,BBK_MSG_KEYDOWN,wp,lp,state);
        }
        break;
    default:
        state=native_gui_GetWindowAdditionalData(window);
        remember(BBK_MSG_KEYDOWN,wp,lp);
        copy_state(state);
        TV_B(MODAL_DONE)=1;
        native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
    }
}

static int selected_point(unsigned state,int x,int y)
{
    unsigned low=TV_W(FIRST),high=TV_W(LAST);
    if(low>high){unsigned tmp=low;low=high;high=tmp;}
    for(unsigned i=low;i<=high;++i)
        if(inside(state,i,x,y))return length(state,i)!=0;
    return 0;
}

static int pen_down(int window,unsigned wp,unsigned lp)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_B(ACCEPTED)=0;
    TV_B(ENTER_READY)=0;
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)))return 0;
    drop_preview(window,0);
    int x=(short)lp,y=(short)(lp>>16);
    if(native_gui_GetCurIme()!=BIM_IME_GUAN){
        Rect ime;
        native_gui_SetRect(&ime,0,180,159,220);
        if(!native_gui_PtInRect(&ime,x,y)){
            native_gui_SetCurIme(BIM_IME_GUAN);
            return 0;
        }
    }
    unsigned selected=TV_B(SELECTED);
    if(selected){
        if(!TV_W(START_HIT))adjust_anchor();
        if(selected_point(state,x,y)){
            clear_selection();
            TV_B(ACCEPTED)=1;
            trim_selection(state);
            finish(window,BBK_MSG_LBUTTONDOWN,wp,lp,state);
            return 1;
        }
    }
    if(selected || TV_W(START_HIT)){
        undo(window);
        native_gui_SendMessage(window,BBK_MSG_PAINT,0,0);
        TV_W(BBK_DICT_PAGE_AT(state,selected_bytes))=0;
        reset_range();
        if(selected){TV_B(SELECTED)=0;TV_B(ACCEPTED)=0;}
    }
    TV_B(PRESSED)=1;
    TV_W(DOWN_X)=x;
    TV_W(DOWN_Y)=y;
    for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
        if(inside(state,i,TV_I(DOWN_X),TV_I(DOWN_Y))){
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
            }
            break;
        }
        if(TV_I(item(state,i)+12)>TV_I(DOWN_Y)){
            TV_W(FIRST)=i-1;
            TV_W(START_HIT)=0;
            TV_B(SELECTED)=0;
            break;
        }
    }
    if(!TV_W(FIRST) && !inside(state,0,TV_I(DOWN_X),TV_I(DOWN_Y)))
        TV_W(FIRST)=TV_H(BBK_DICT_PAGE_AT(state,token_count));
    unsigned first=TV_W(FIRST);
    TV_W(PREVIOUS)=first;
    if(TV_B(BBK_DICT_PAGE_AT(state,selection_enabled))==1 && TV_B(PRESSED)){
        TV_W(LAST)=first;
        TV_W(ACTIVE)=1;
    }
    capture();
    return 1;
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
            unsigned sym=TV_B(cursor+1)&7;
            int margin=TV_W(START_HIT) ? 0 : 1;
            if((sym==1 && (int)size>4+margin) ||
               ((sym==2 || sym==3) && (int)size>6+margin))
                TV_B(BBK_DICT_PAGE_AT(state,family))=2;
            break;
        }
        if(c>128){
            if(backward || !punctuation(cursor)){TV_B(BBK_DICT_PAGE_AT(state,family))=2;break;}
            offset+=2;
        }else ++offset;
    }while((int)offset<(int)size);
    if(!TV_B(BBK_DICT_PAGE_AT(state,family)) && TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)))TV_B(BBK_DICT_PAGE_AT(state,family))=1;
}

static int pen_move(int window,unsigned lp)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_B(ENTER_READY)=0;
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)))return 0;
    unsigned active=native_gui_GetActiveWindow();
    if(TV_W(TV_POPUP)==active)return 0;
    if(TV_B(PRESSED)){
        int x=(short)lp,y=(short)(lp>>16);
        TV_W(MOVE_X)=x;
        TV_W(MOVE_Y)=y;
        TV_W(ACTIVE)=1;
        for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
            if(inside(state,i,x,y)){TV_W(CURRENT)=i;break;}
            if(TV_I(item(state,i)+12)>y){TV_W(CURRENT)=i-1;break;}
        }
        if(!TV_W(CURRENT) && !inside(state,0,x,y))TV_W(CURRENT)=TV_H(BBK_DICT_PAGE_AT(state,token_count));
        drag_delta(window,state);
    }
    state=native_gui_GetWindowAdditionalData(window);
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)) || !TV_B(PRESSED))return 1;
    unsigned prev=TV_W(PREVIOUS);
    if(prev==TV_W(FIRST) && (!length(state,prev) || !TV_W(START_HIT)))return 0;
    TV_W(ACTIVE)=1;
    TV_W(LAST)=TV_W(PREVIOUS);
    select_text(state);
    if(TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)) && TV_B(PRESSED))TV_B(SELECTED)=1;
    return 1;
}

static void clear_endpoints(void)
{
    TV_B(SELECTED)=0;
    TV_W(FIRST)=0;
    TV_W(LAST)=0;
    TV_W(CURRENT)=0;
    TV_B(PRESSED)=0;
}

static int pen_up(int window,unsigned lp)
{
    char query[200];
    native_runtime_memset((unsigned)query,0,sizeof query);
    unsigned state=native_gui_GetWindowAdditionalData(window);
    TV_W(UP_X)=(short)lp;
    TV_W(UP_Y)=(short)(lp>>16);
    TV_B(ENTER_READY)=1;
    unsigned active=native_gui_GetActiveWindow();
    if(TV_W(TV_POPUP)==active)return 0;
    if(!TV_B(BBK_DICT_PAGE_AT(state,selection_enabled)) || !TV_B(PRESSED))return 1;
    if(TV_B(ACCEPTED)==1){TV_B(ACCEPTED)=0;return 1;}
    TV_W(ACTIVE)=1;
    for(unsigned i=0;i<TV_H(BBK_DICT_PAGE_AT(state,token_count));++i){
        if(inside(state,i,TV_I(UP_X),TV_I(UP_Y))){
            TV_W(LAST)=i;
            break;
        }
    }
    unsigned last=TV_W(LAST),ch=TV_B(source(state,last));
    unsigned first=TV_W(FIRST);
    if(first==last && first<(unsigned)TV_H(BBK_DICT_PAGE_AT(state,token_count))-1 && letter(ch) &&
       length(state,first) && length(state,first+1) && letter(TV_B(source(state,last+1)))){
        reverse(window,state,last+1);
        TV_B(TWO_WORDS)=1;
        ++TV_W(LAST);
    }else TV_B(TWO_WORDS)=0;
    if(!TV_W(LAST) && !inside(state,0,TV_I(UP_X),TV_I(UP_Y)))TV_W(LAST)=TV_H(BBK_DICT_PAGE_AT(state,token_count));
    if(TV_W(LAST)==TV_W(FIRST)){
        if(!length(state,TV_W(LAST))){
            clear_endpoints();
            TV_W(ACTIVE)=0;
            return 1;
        }
        if(!TV_W(START_HIT)){
            clear_endpoints();
            return 0;
        }
    }
    select_text(state);
    if(!TV_W(BBK_DICT_PAGE_AT(state,selected_bytes)) || !TV_B(PRESSED)){
        clear_endpoints();
        return 1;
    }
    if(TV_W(START_HIT))TV_B(SELECTED)=1;
    capture();
    last=TV_W(LAST);
    if(!length(state,last))return 1;
    ch=TV_B(source(state,last));
    if((!letter(ch) || TV_W(FIRST)!=last) && !TV_B(TWO_WORDS))return 1;
    drop_preview(window,0);
    TV_W(TV_POPUP)=native_dictionary_CreatePreview(window);
    if(TV_B(TWO_WORDS)){
        first=TV_W(FIRST);
        last=TV_W(LAST);
        native_runtime_strncpy((unsigned)query,source(state,first),length(state,first)+length(state,last));
    }else{
        last=TV_W(LAST);
        native_runtime_strncpy((unsigned)query,source(state,last),length(state,last));
    }
    native_dictionary_LookupPreview(TV_I(TV_POPUP),TV_H(DOWN_X),TV_H(DOWN_Y),query);
    return 1;
}

static void close_text(int window,unsigned lp)
{
    if(TV_B(MODAL_DONE))TV_B(MODAL_DONE)=0;
    else if(TV_W(TV_POPUP)){
        drop_preview(window,0);
        native_gui_UpdateWindow(window,1);
        return;
    }else{
        remember(BBK_MSG_KEYDOWN,BBK_SCANCODE_ESCAPE,lp);
        release_snapshot();
    }
    drop_preview(window,0);
    release_font(TV_MAIN_FONT);
    native_gui_messagebox_CloseIME();
    native_dictionary_DictViewRelease(window);
    native_gui_DestroyMainWindow(window);
    native_gui_PostQuitMessage(window);
}

DICT_FN(native_dictionary_TextViewProc)
int native_dictionary_TextViewProc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned state;
    switch(message){
    case BBK_MSG_CREATE:
        native_dictionary_DictViewAllocate(window);
        break;
    case BBK_MSG_SPEAK:case BBK_MSG_SETTING:
        TV_W(TV_SAVED_IME)=native_gui_GetCurIme();
        TV_B(TV_RESTORE_IME)=1;
        TV_B(SKIP_PAINT)=1;
        /* fall through */
    case BBK_MSG_HOTKEY:
        state=native_gui_GetWindowAdditionalData(window);
        capture();
        finish(window,message,wp,lp,state);
        break;
    case BBK_MSG_VSCROLL:
        if(scroll(window,wp,(int)lp))return 0;
        break;
    case BBK_MSG_PAINT:
        paint_text(window);
        break;
    case BBK_MSG_CHAR:{
        state=native_gui_GetWindowAdditionalData(window);
        if(wp==32 || wp==27 || wp==10 || wp==8)break;
        unsigned language=TV_B(TV_LANGUAGE);
        if((language==0 && wp>127) || (language==1 && wp<=127))break;
        capture();
        finish(window,message,wp,lp,state);
        return 0;
    }
    case BBK_MSG_DV_SETTEXT:
        attach_text(window,lp);
        break;
    case BBK_MSG_IMECHANGE:
        native_gui_GetCurIme();
        drop_preview(window,0);
        native_gui_UpdateWindow(window,1);
        break;
    case BBK_MSG_KILLFOCUS:{
        unsigned focus=native_gui_GetFocus();
        if(TV_W(TV_POPUP)==focus)break;
        if(!TV_W(START_HIT) && TV_W(FIRST))adjust_anchor();
        undo(window);
        clear_selection();
        break;
    }
    case BBK_MSG_KEYDOWN:
        key_down(window,wp,lp);
        break;
    case BBK_MSG_LBUTTONDOWN:
        if(pen_down(window,wp,lp))return 0;
        break;
    case BBK_MSG_MOUSEMOVE:
        if(pen_move(window,lp))return 0;
        break;
    case BBK_MSG_LBUTTONUP:
        if(pen_up(window,lp))return 0;
        break;
    case BBK_MSG_MOUSEMOVEIN:
        if(!wp){
            TV_B(ENTER_READY)=1;
            if(!TV_W(TV_POPUP))capture();
        }
        return 0;
    case BBK_MSG_HELP:
        native_gui_Help(window,(unsigned char *)TV_W(BBK_DICT_HELP_TEXT));
        break;
    case BBK_MSG_CLOSE:
        close_text(window,lp);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
