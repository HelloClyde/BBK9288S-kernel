/* SPDX-License-Identifier: Apache-2.0
 * Result lists and navigation. The result frame stores real row numbers
 * even when a wildcard page is sparse. List-box indices are relative.
 */
#include "native_file_panel_rom.h"
#include "native_dictionary_labels_rom.h"
#include "native_power_display_ram.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_key_list.h"
#include "native_dictionary_viewer.h"
#include "native_gui_ime.h"
int native_dictionary_ReadBufferedText(int,unsigned char *,int,int);
int native_dictionary_SearchBufferedWord(const char *);
int native_dictionary_SearchWord(const char *);
int native_dictionary_FindCurrentWord(const char *);
unsigned native_dictionary_CollectWildcardRows(const char *,unsigned,unsigned char,int,unsigned,unsigned char,int);
#include "native_gui_window_lifecycle_api.h"
unsigned native_gui_MoveWindow(int,int,int,int,int,unsigned);

#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define H(a) (*(volatile unsigned short *)(unsigned)(a))
enum { BOTTOM=BBK_DICT_LIST(result_client.bottom), LOADED=BBK_DICT_LIST(loaded), EDIT=BBK_DICT_LIST(edit), LIST=BBK_DICT_LIST(list), VIEW=BBK_DICT_LIST(result_view),
       INITIAL=BBK_DICT_LIST(initial), FIRST_MATCH=BBK_DICT_LIST(first_match), LAST=BBK_DICT_LIST(last), SELECTED=BBK_DICT_LIST(selected),
       START=BBK_DICT_LIST(start), ROWS=BBK_DICT_LIST(rows), BUFFERED=BBK_DICT_ROWS_ADDR(buffered),
       IME=BBK_DICT_RESULTS_RAM(ime), EMPTY=BBK_DICT_RESULTS_RAM(empty), PREVIOUS_EMPTY=BBK_DICT_RESULTS_RAM(previous_empty), PAGE=BBK_DICT_RESULTS_RAM(page_size),
       LIST_DELETE=BBK_DICT_RESULTS_RAM(list_delete), PENDING=BBK_DICT_RESULTS_RAM(pending), OVERFLOW=BBK_DICT_RESULTS_RAM(overflow),
       FONT=BBK_DICT_RESULTS_RAM(font), ACCEPTED=BBK_DICT_RESULTS_RAM(accepted), REJECTED=BBK_DICT_RESULTS_RAM(rejected) };

static unsigned row_at(unsigned n){return W(ROWS+4u*n);}
static int total(void){return (int)W(W(VIEW)+124);}
static const char *query(void){return (const char *)(W(VIEW)+4);}
static void select_row(void){native_gui_SendMessage(W(LIST),0xf19e,W(SELECTED),0);}
static void clear_rows(void){native_gui_SendMessage(W(LIST),0xf184,0,0);}
static void read_rows(int first,unsigned char *out,int count)
{
    if(B(BUFFERED))native_dictionary_ReadBufferedText(first,out,800,count);
    else native_dictionary_ReadText(first,out,800,count);
}

DICT_FN(native_dictionary_ResultLine)
unsigned native_dictionary_ResultLine(unsigned base,int row)
{
    unsigned p=base;
    for(int i=0;i<row;++i){
        if(B(p)){
            do{
                ++p;
                if((int)(p-base)>801)return 0;
            }while(B(p));
        }
        ++p;
    }
    return p;
}

static void add_line(unsigned char *formatted,const unsigned char *text)
{
    native_dictionary_FormatListText(formatted,text);
    native_gui_SendMessage(W(LIST),0xf180,0,(unsigned)formatted);
}

DICT_FN(native_dictionary_FillResultPage)
void native_dictionary_FillResultPage(int window,int first,int selected)
{
    (void)window;
    unsigned char words[804],formatted[120];
    W(LOADED)=first;
    clear_rows();
    unsigned end=(unsigned)first+B(PAGE);
    unsigned view=W(VIEW);
    int count=(int)end>(int)W(view+124) ? (short)(H(view+124)-(unsigned)first) : (int)B(PAGE);
    W(LAST)=count-1;
    if(selected>count-1)selected=count-1;
    W(SELECTED)=selected;
    read_rows(first,words,count);
    W(W(VIEW)+104)=first;
    for(int i=0;i<count;++i){
        W(ROWS+4u*i)=(unsigned)first+i;
        unsigned text=native_dictionary_ResultLine((unsigned)words,i);
        if(text)add_line(formatted,(const unsigned char *)text);
    }
    native_gui_SendMessage(W(LIST),0xf19e,selected,0);
}

DICT_FN(native_dictionary_HasWildcard)
unsigned native_dictionary_HasWildcard(const char *text)
{
    unsigned p=(unsigned)text;
    unsigned c=B(p);
    if(c){
        c=B(p);
        do{
            if(c=='*' || c=='?')return 1;
            c=B(++p);
        }while(c);
    }
    return 0;
}

static void refill(int window)
{
    int first=(int)W(START);
    int selected=(int)W(SELECTED);
    native_dictionary_FillResultPage(window,first,selected);
}

DICT_FN(native_dictionary_LoadPlainPage)
void native_dictionary_LoadPlainPage(int window,const char *text,int direction)
{
    char scratch[100];
    native_runtime_memset((unsigned)scratch,0,100);
    native_runtime_strlen((unsigned)text);
    if(!direction){
        int first=0;
        if(B((unsigned)text)){
            first=B(BUFFERED) ? native_dictionary_SearchBufferedWord(text) : native_dictionary_SearchWord(text);
            if(first<0){
                if(W(INITIAL)!=1)return;
                first=0;
            }
        }
        W(SELECTED)=0;
        W(START)=first;
    }
    refill(window);
}

DICT_FN(native_dictionary_MovePlainPage)
void native_dictionary_MovePlainPage(int window,const char *text,int direction,int step)
{
    if(direction==2){
        unsigned selected=W(SELECTED);
        if((int)(selected+(unsigned)step)<=(int)W(LAST)){
            W(SELECTED)=selected+1;
            select_row();
            return;
        }
        unsigned next=row_at(W(SELECTED))+1u;
        int limit=total();
        if((int)next>=limit)return;
        unsigned first=W(START)+(unsigned)step;
        if((int)first>=limit)return;
        W(START)=first;
    }else if(direction==1){
        unsigned selected=W(SELECTED);
        if((int)(selected-(unsigned)step)>=0){
            W(SELECTED)=selected-1;
            select_row();
            return;
        }
        unsigned first=W(START)-(unsigned)step;
        W(START)=first;
        if((int)first<0){
            W(START)=0;
            W(SELECTED)=0;
        }
    }else if(direction){
        select_row();
        return;
    }
    native_dictionary_LoadPlainPage(window,text,direction);
}

DICT_FN(native_dictionary_LoadWildcardPage)
void native_dictionary_LoadWildcardPage(int window,const char *text,int direction,int step)
{
    char prefix[4];
    unsigned char formatted[120];
    unsigned char count=0;
    prefix[0]=(char)B((unsigned)text);
    prefix[1]=0;
    unsigned words=native_runtime_malloc(0x2800);
    if(!direction){
        int first=native_dictionary_FindCurrentWord(prefix);
        if(first!=-1){
            count=native_dictionary_CollectWildcardRows(text,words,9,first,ROWS,0,total());
            if(count){
                W(FIRST_MATCH)=row_at(0);
                W(SELECTED)=0;
            }
        }
    }else if(direction==1){
        unsigned last=W(LAST);
        unsigned first,n;
        if((int)last<=7){
            if((int)(last+1u)>=step){
                first=row_at(last+1u-(unsigned)step)+1u;
                n=B(LAST)+2u;
            }else{
                first=row_at(0);
                n=(unsigned)step;
            }
        }else{
            first=row_at(last+1u-(unsigned)step);
            n=B(LAST)+1u;
        }
        count=native_dictionary_CollectWildcardRows(text,words,n,(int)first,ROWS,0,total());
    }else if(direction==2){
        unsigned first=row_at((unsigned)step-1u)+1u;
        count=native_dictionary_CollectWildcardRows(text,words,9,(int)first,ROWS,1,total());
    }
    if(!count){
        native_runtime_free(words);
        clear_rows();
        native_gui_ShowWindow(W(LIST),0);
        B(EMPTY)=1;
        native_gui_MessageBox(window,(const signed char *)BBK_DICT_WINDOW_ROM(no_match),
                              (const signed char *)BBK_DICT_WINDOW_ROM(notice),0x100000);
        return;
    }
    B(EMPTY)=0;
    W(LAST)=count-1;
    if((int)W(SELECTED)>count-1)W(SELECTED)=count-1;
    clear_rows();
    for(unsigned i=0;i<count;++i){
        unsigned line=native_dictionary_ResultLine(words,i);
        if(line)add_line(formatted,(const unsigned char *)line);
    }
    select_row();
    native_runtime_free(words);
}

DICT_FN(native_dictionary_MoveWildcardPage)
void native_dictionary_MoveWildcardPage(int window,const char *text,int direction,int step)
{
    if(direction==2){
        unsigned selected=W(SELECTED);
        int last=(int)W(LAST);
        if((int)(selected+(unsigned)step)<=last){
            W(SELECTED)=selected+1;
            select_row();
            return;
        }
        if(last<=7)return;
        unsigned row=row_at(W(SELECTED));
        int limit=total();
        if((int)(row+1)>=limit || (int)(row+(unsigned)step+1u)>limit)return;
    }else if(direction==1){
        unsigned selected=W(SELECTED);
        if((int)(selected-(unsigned)step)>=0){
            W(SELECTED)=selected-1;
            select_row();
            return;
        }
        int row=(int)row_at(W(SELECTED));
        if(row<=(int)W(FIRST_MATCH))return;
    }else if(direction){
        select_row();
        return;
    }
    native_dictionary_LoadWildcardPage(window,text,direction,step);
}

static int skip_prefix(unsigned c){return c=='*' || c=='?' || c==' ';}

DICT_FN(native_dictionary_RefreshResults)
void native_dictionary_RefreshResults(int window,int direction,int step)
{
    char scratch[100];
    unsigned length=native_gui_SendMessage(W(EDIT),0x132,0,0);
    native_gui_SendMessage(W(EDIT),0x133,length,(unsigned)scratch);
    unsigned p=(unsigned)scratch;
    if(skip_prefix(B(p))){
        while(skip_prefix(B(p)))++p;
        native_gui_SendMessage(W(EDIT),0x134,0,B(p) ? p : BBK_DICT_WINDOW_ROM(edit_empty));
    }
    B(W(VIEW)+4)=0;
    native_runtime_strcpy(W(VIEW)+4,p);
    const char *text=(const char *)p;
    if(native_dictionary_HasWildcard(text))
        native_dictionary_MoveWildcardPage(window,text,direction,step);
    else native_dictionary_MovePlainPage(window,text,direction,step);
}

/* 0204dfc0. The shared view extends past the controller's 128-byte
 * prefix. +128 carries a signed last index, +132 the saved row map. */
static void save_message(int message,unsigned wp,unsigned lp)
{
    W(BBK_DICT_MODAL(message))=message;
    W(BBK_DICT_MODAL(wp))=wp;
    W(BBK_DICT_MODAL(lp))=lp;
}

static void resize_list(unsigned margin)
{
    int height=(int)(W(BOTTOM)-margin);
    native_gui_MoveWindow(W(LIST),1,33,158,height,1);
}

static void measure(void)
{
    unsigned rect[4];
    native_gui_GetClientRect(W(LIST),rect);
    unsigned height=native_gui_SendMessage(W(LIST),0xf1a1,0,0);
    height+=native_gui_SendMessage(W(LIST),0xf1b2,0,0);
    B(PAGE)=native_runtime_map_divide(rect[3]-rect[1]+1u,height);
}

static void show_saved_rows(void)
{
    unsigned char formatted[100],word[804];
    clear_rows();
    for(unsigned i=0;(int)i<=(int)W(LAST);++i){
        if(B(BUFFERED))native_dictionary_ReadBufferedText((int)row_at(i),word,800,1);
        else native_dictionary_ReadText((int)row_at(i),word,800,1);
        add_line(formatted,word);
    }
    select_row();
}

static void initialize(int window)
{
    native_gui_GetClientRect(window,(unsigned *)BBK_DICT_LIST(result_client));
    B(EMPTY)=0;
    W(EDIT)=native_gui_CreateWindowEx(BBK_DICT_WINDOW_ROM(edit_class),BBK_DICT_WINDOW_ROM(edit_empty),0x8000000,0,110,38,8,120,20,window,0);
    unsigned view=W(VIEW);
    unsigned margin=33;
    if(B(view+116)==1){
        unsigned source=H(view+114);
        native_gui_SetImeFilter(source ? 0x1ce : 0x1e1);
        native_gui_SetCurIme(source ? 2 : 1);
        native_gui_OpenImeWindow(window);
        int ime=native_gui_GetCurIme();
        margin=ime==128 ? 69 : ime==64 ? 89 : source ? 116 : 84;
    }
    int height=(int)(W(BOTTOM)-margin);
    W(LIST)=native_gui_CreateWindowEx(BBK_DICT_WINDOW_ROM(result_class),BBK_DICT_WINDOW_ROM(edit_empty),0x8008001,0,120,1,33,158,height,window,0);
    native_dictionary_SetContextText((const char *)(H(W(VIEW)+114) ? BBK_DICT_CONFIG_ROM(help_input) : BBK_DICT_CONFIG_ROM(help_query)));
    measure();
    native_gui_SetFocus(W(EDIT));
    native_gui_SendMessage(W(EDIT),0xf0c5,100,0);
    unsigned text=W(VIEW)+4;
    native_gui_SendMessage(W(EDIT),0x134,0,text);
    if(B(W(VIEW)+117)){
        W(INITIAL)=1;
        native_dictionary_RefreshResults(window,0,0);
        W(INITIAL)=0;
        return;
    }
    if(!B(W(VIEW)+119)){
        native_gui_SetCurIme(W(IME));
        native_gui_SendMessage(window,0x7f7,0,0);
    }else{
        B(W(VIEW)+119)=0;
        view=W(VIEW);
        W(START)=W(view+104);
        W(SELECTED)=W(view+108);
        native_gui_SetCurIme(W(view+120));
        native_gui_SendMessage(window,0x7f7,0,0);
        if(native_dictionary_HasWildcard(query())){
            W(LAST)=W(W(VIEW)+128);
            if((int)W(LAST)>=0){
                unsigned rows=W(VIEW)+132;
                unsigned i=0;
                do{
                    W(ROWS+4u*i)=W(rows+4u*i);
                    ++i;
                }while((int)i<=(int)W(LAST));
            }
        }
    }
    W(INITIAL)=0;
    if(native_dictionary_HasWildcard(query()))show_saved_rows();
    else refill(window);
}

static void ime_change(int window)
{
    unsigned margin=0;
    switch(native_gui_GetCurIme()){
    case 1: case 32:margin=84;break;
    case 2: case 4: case 8:margin=116;break;
    case 64:margin=89;break;
    case 128:margin=69;break;
    case 256:margin=33;break;
    }
    if(margin){
        resize_list(margin);
        B(W(VIEW)+116)=margin!=33;
    }
    native_gui_SendMessage(W(LIST),0xf1a0,0,16);
    measure();
    if(native_dictionary_HasWildcard(query()))show_saved_rows();
    else{
        unsigned page=B(PAGE);
        unsigned selected=W(SELECTED);
        if((int)selected>=(int)page){
            W(START)=W(START)+selected-page+1u;
            W(SELECTED)=page-1u;
        }
        refill(window);
    }
    native_gui_UpdateWindow(window,1);
}

static void erase(void)
{
    native_gui_SendMessage(W(EDIT),0x10,14,0);
}

static int accept_character(unsigned *value)
{
    unsigned key=*value;
    B(LIST_DELETE)=0;
    if(H(W(VIEW)+114)){
        unsigned char length=(unsigned char)native_gui_SendMessage(W(EDIT),0x132,0,0);
        if(length>39 && key>0x80){
            if(B(PENDING) && !B(REJECTED) && !B(OVERFLOW)){
                erase();
                B(PENDING)=0;
            }else{
                B(OVERFLOW)=1;
                return 0;
            }
        }else B(OVERFLOW)=0;
        if((unsigned char)key<=127){
            if(key-'A'<=25u || skip_prefix(key))return 0;
            return 1;
        }
    }else{
        unsigned char length=(unsigned char)native_gui_SendMessage(W(EDIT),0x132,0,0);
        if(length>99 && (!B(PENDING) || B(REJECTED)))return 0;
        if(!native_gui_SendMessage(W(EDIT),0x132,0,0) ||
           !native_gui_SendMessage(W(EDIT),0xf0dc,0,0)){
            if(skip_prefix(key))return 0;
        }
        if(key==0xbfa3)key='?';
        if(key==0xf9a1)key='*';
        *value=key;
        int ime=native_gui_GetCurIme();
        int normal=key-'a'<=25u || key-'A'<=25u || skip_prefix(key);
        if(ime!=64 && ime!=128)return normal;
        if(!normal && key!=8 && key!=10 && key!=27){
            B(REJECTED)=1;
            return 0;
        }
    }
    if(B(PENDING)){
        if(!B(REJECTED))erase();
        else B(REJECTED)=0;
        B(PENDING)=0;
    }else B(REJECTED)=0;
    return 1;
}

static void step_down(int window)
{
    if(B(EMPTY))return;
    unsigned view=W(VIEW);
    if(B(view+116)!=1){
        native_dictionary_RefreshResults(window,2,1);
        return;
    }
    B(view+116)=0;
    native_gui_SetCurIme(256);
    resize_list(33);
    measure();
    if(native_dictionary_HasWildcard(query())){
        if(!B(EMPTY)){
            unsigned next=W(SELECTED)+1u;
            if((int)next<=(int)W(LAST))W(SELECTED)=next;
        }
        show_saved_rows();
    }else{
        unsigned page=B(PAGE);
        unsigned start=W(START);
        int limit=total();
        unsigned count=(int)(page+start)>limit ? (unsigned)limit-start : (unsigned)B(PAGE);
        W(LAST)=count-1u;
        unsigned next=W(SELECTED)+1u;
        if((int)next<=(int)W(LAST))W(SELECTED)=next;
        refill(window);
    }
}

static void accept_selection(int window,unsigned wp,unsigned lp,int close_ime)
{
    B(ACCEPTED)=1;
    unsigned selected=native_gui_SendMessage(W(LIST),0xf19f,0,0);
    W(W(VIEW)+108)=selected;
    W(SELECTED)=selected;
    if(close_ime)native_gui_messagebox_CloseIME();
    save_message(16,wp,lp);
    native_gui_SendMessage(window,0x66,0,0);
}

static int handle_key(int window,unsigned wp,unsigned lp)
{
    switch((unsigned short)wp){
    case 1:
        W(INITIAL)=1;
        B(W(VIEW)+117)=1;
        native_gui_PostMessage(window,0x66,0,0);
        break;
    case 14:
        B(PENDING)=lp==255;
        if(lp==255)return 0;
        break;
    case 28:
        if(!B(EMPTY))accept_selection(window,wp,lp,1);
        break;
    case 0x67:
        if(!B(EMPTY))native_dictionary_RefreshResults(window,1,1);
        break;
    case 0x68:native_dictionary_RefreshResults(window,1,9);break;
    case 0x69:{
        unsigned char scratch[200];
        native_runtime_memset((unsigned)scratch,0,100);
        native_runtime_memset((unsigned)scratch+100,0,100);
        if(B(LIST_DELETE)){
            erase();
            B(LIST_DELETE)=0;
            B(REJECTED)=1;
        }else native_gui_SendMessage(W(LIST),0x10,wp,lp);
        return 0;
    }
    case 0x6a:native_gui_SendMessage(W(LIST),0x10,wp,lp);break;
    case 0x6c:step_down(window);break;
    case 0x6d:native_dictionary_RefreshResults(window,2,9);break;
    }
    return 1;
}

static void command(int window,unsigned wp,unsigned lp)
{
    unsigned event=wp>>16;
    if((unsigned short)wp==110 && event==0x300){
        B(PREVIOUS_EMPTY)=B(EMPTY)!=0;
        B(EMPTY)=0;
        native_gui_ShowWindow(W(LIST),16);
        native_dictionary_RefreshResults(window,0,0);
    }else if((unsigned short)wp==120){
        if(event==7)accept_selection(window,28,lp,0);
        else if(event==4)native_gui_SetFocus(W(EDIT));
        else if(event==8){
            B(LIST_DELETE)=1;
            B(REJECTED)=1;
            erase();
        }
    }
}

static void close_result(int window,unsigned lp)
{
    unsigned ime=native_gui_GetCurIme();
    W(IME)=ime;
    unsigned view=W(VIEW);
    W(view+120)=ime;
    if(native_dictionary_HasWildcard((const char *)(view+4))){
        if((int)W(LAST)>=0){
            unsigned rows=W(VIEW)+132;
            unsigned i=0;
            do{
                W(rows+4u*i)=row_at(i);
                ++i;
            }while((int)i<=(int)W(LAST));
        }
        unsigned v=W(VIEW);
        W(v+128)=W(LAST);
    }
    native_gui_messagebox_CloseIME();
    unsigned status=PWR_WINDOW;
    if(status)native_gui_SendMessage(status,0x7f7,0,0);
    if(!B(ACCEPTED)){
        save_message(16,1,lp);
        W(SELECTED)=0;
        W(START)=0;
    }else B(ACCEPTED)=0;
    native_gui_DestroyControl(W(EDIT));
    native_gui_DestroyControl(W(LIST));
    native_gui_DestroyLogFont((struct T_GUI_LogFont *)W(FONT));
    W(FONT)=0;
    native_gui_DestroyMainWindow(window);
    native_gui_PostQuitMessage(window);
}

DICT_FN(native_dictionary_ResultViewProc)
int native_dictionary_ResultViewProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:initialize(window);break;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        struct T_GUI_LogFont *font=(struct T_GUI_LogFont *)W(FONT);
        if(font){
            native_gui_DestroyLogFont(font);
            W(FONT)=0;
        }
        W(FONT)=(unsigned)native_gui_SetHdcFont((int)dc,0);
        native_gui_TextOutLen((int)dc,5,11,(const signed char *)BBK_DICT_WINDOW_ROM(prompt),5);
        native_gui_EndPaint(window,dc);
        break;
    }
    case 0x11:if(!accept_character(&wp))return 0;break;
    case 0x10:if(!handle_key(window,wp,lp))return 0;break;
    case 0x120:command(window,wp,lp);break;
    case 0x7f7:ime_change(window);break;
    case 0x7fd:native_gui_Help(window,(unsigned char *)W(BBK_DICT_HELP_TEXT));break;
    case 0x7fe:
        native_gui_messagebox_CloseIME();
        save_message(message,wp,lp);
        native_gui_PostMessage(window,0x66,0,0);
        B(ACCEPTED)=1;
        break;
    case 0x66:
        close_result(window,lp);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
