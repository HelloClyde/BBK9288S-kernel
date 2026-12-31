/* SPDX-License-Identifier: Apache-2.0
 * 9288S dictionary viewer registration and window data access.
 */
#include "native_gui_window_calls.h"
#include "native_window_fields.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_page_ram.h"
#include "native_gui_boot.h"
#include "native_runtime.h"
#include "basic_controls_abi.h"

int native_dictionary_DictViewProc(int,int,unsigned,unsigned);
#include "native_runtime_bytes.h"
void native_gui_RectReverse(int,int,int,int,int);

enum { CLASS_DICTVIEW=BBK_DICT_TEXT_ROM(class_name), VIEW_SIZE=BBK_DICT_PAGE_SIZE };

BOOT_FN(native_gui_boot_RegisterDictView)
unsigned native_gui_boot_RegisterDictView(void)
{
    /* The stock no-argument constructor left word +20 unwritten.
     * RegisterWindowClass copies it even with mask 0. Define this new
     * descriptor's class data as zero. A query before the first setter
     * can differ from the old stack residue. Caller descriptors are unchanged. */
    volatile BasicClassInfo info;
    info.name=CLASS_DICTVIEW;
    info.mask=0;
    info.style=0;
    info.additional_data=0;
    info.background=native_gui_GetSysPixelIndex(15);
    info.callback=native_dictionary_DictViewProc;
    return native_gui_RegisterWindowClass((struct T_GUI_WndClass *)&info);
}

BOOT_FN(native_dictionary_UnregisterDictView)
unsigned native_dictionary_UnregisterDictView(void)
{
    return native_gui_UnregisterWindowClass((const signed char *)CLASS_DICTVIEW);
}

BOOT_FN(native_gui_SetWindowAdditionalData)
unsigned native_gui_SetWindowAdditionalData(int hwnd,unsigned value)
{
    unsigned window=(unsigned)hwnd;
    if(!window || BOOT_H(GUI_WINDOW_ADDR(window,tag))!=DESKTOP_WINDOW_TAG)return 0;
    unsigned previous=BOOT_W(GUI_WINDOW_ADDR(window,additional_data));
    BOOT_W(GUI_WINDOW_ADDR(window,additional_data))=value;
    return previous;
}

BOOT_FN(native_dictionary_DictViewAllocate)
unsigned native_dictionary_DictViewAllocate(int window)
{
    unsigned state=native_runtime_malloc(VIEW_SIZE);
    /* 0204fbbA precedes the allocation test at 0204fbc2. A null result
     * therefore remains outside the safe domain of this factory routine. */
    unsigned cleared=native_runtime_memset(state,0,VIEW_SIZE);
    if(!state)return cleared;
    return native_gui_SetWindowAdditionalData(window,state);
}

BOOT_FN(native_dictionary_DictViewRelease)
void native_dictionary_DictViewRelease(int window)
{
    unsigned state=native_gui_GetWindowAdditionalData((unsigned)window);
    if(state)native_runtime_free(state);
    /* The original does not clear the window slot after free. */
}

BOOT_FN(native_dictionary_DictViewScroll)
void native_dictionary_DictViewScroll(int window,int direction,unsigned lines)
{
    unsigned state=native_gui_GetWindowAdditionalData((unsigned)window);
    volatile unsigned short *top=(volatile unsigned short *)(BBK_DICT_PAGE_AT(state,first_line));
    volatile unsigned short *page=(volatile unsigned short *)(BBK_DICT_PAGE_AT(state,page_lines));
    volatile unsigned short *total=(volatile unsigned short *)(BBK_DICT_PAGE_AT(state,total_lines));
    unsigned visible=*page;
    if(visible>=*total)return;
    if(direction==1){
        *top=*top>lines ? (unsigned short)(*top-lines) : 0;
    }else if(direction==2){
        visible=*page;
        unsigned first=*top;
        unsigned count=*total;
        if(visible+first>=count)return;
        if(first+lines<count)*top=(unsigned short)(*top+lines);
    }
    unsigned first=*top;
    visible=*page;
    if(first+visible>*total){
        unsigned count=*total;
        *top=(unsigned short)(count-*page);
    }
    Rect client;
    native_gui_GetClientRect((unsigned)window,(unsigned *)&client);
    native_gui_InvalidateRect((unsigned)window,&client,1);
}

static inline __attribute__((always_inline)) void reverse_selection(int window,unsigned item)
{
    native_gui_SetInstantPaint(1);
    unsigned right=BOOT_W(BBK_DICT_TOKEN_AT(item,hit.right));
    unsigned left=BOOT_W(BBK_DICT_TOKEN_AT(item,hit.left));
    unsigned bottom=BOOT_W(BBK_DICT_TOKEN_AT(item,hit.bottom));
    unsigned top=BOOT_W(BBK_DICT_TOKEN_AT(item,hit.top));
    int x=(int)BOOT_W(BBK_DICT_TOKEN_AT(item,hit.left));
    int y=(int)BOOT_W(BBK_DICT_TOKEN_AT(item,hit.top));
    native_gui_RectReverse(window,x,y,(int)(right-left),(int)(bottom-top));
    native_gui_SetInstantPaint(0);
}

BOOT_FN(native_dictionary_DictViewReverse)
void native_dictionary_DictViewReverse(int window,int active,int first,int last,
                                       int x,int y,unsigned cancelled)
{
    unsigned state=native_gui_GetWindowAdditionalData((unsigned)window);
    if(!active)return;
    const unsigned items=BBK_DICT_PAGE_AT(state,tokens);
    if(last>=first && first==0 &&
       !native_gui_PtInRect((const volatile Rect *)BBK_DICT_TOKEN_AT(items,hit),x,y)){
        if(!cancelled && BOOT_W(BBK_DICT_PAGE_AT(state,selected_bytes)))reverse_selection(window,items);
        return;
    }
    int low=first<last ? first : last;
    int high=first<last ? last : first;
    for(int index=low;index<=high;index=(int)((unsigned)index+1u)){
        unsigned item=items+BBK_DICT_TOKEN_SIZE*(unsigned)index;
        if(BOOT_W(BBK_DICT_TOKEN_AT(item,length)))reverse_selection(window,item);
    }
}
