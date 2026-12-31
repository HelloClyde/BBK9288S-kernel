/* SPDX-License-Identifier: Apache-2.0
 * Original DictView child control and modal TextView scrolling. */
#ifndef NATIVE_DICTIONARY_VIEW_SCROLL_H
#define NATIVE_DICTIONARY_VIEW_SCROLL_H
#include "native_dictionary_view_messages.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_textview.h"

enum NativeViewScrollbar {
    BBK_SB_VERT=2,
    BBK_SIF_RANGE=1, BBK_SIF_PAGE=2, BBK_SIF_POS=4
};
_Static_assert(BBK_SB_PAGEUP-BBK_SB_LINEUP==BBK_SB_PAGEDOWN-BBK_SB_LINEDOWN,
               "page requests map to the matching line directions");

/* The SDK reads only the masked words. Do not read or set cbSize or
 * nTrackPos. Repeated page/line reads follow the original volatile order. */
static inline __attribute__((always_inline)) void
dictionary_scroll_info(T_GUI_ScrollInfo *info,unsigned state)
{
    info->fMask=BBK_SIF_RANGE|BBK_SIF_PAGE|BBK_SIF_POS;
    info->nMax=TV_H(BBK_DICT_PAGE_AT(state,total_lines));
    info->nMin=0;
    unsigned page=TV_H(BBK_DICT_PAGE_AT(state,page_lines));
    unsigned total=TV_H(BBK_DICT_PAGE_AT(state,total_lines));
    info->nPage=page<total ? page : total;
    info->nPos=TV_H(BBK_DICT_PAGE_AT(state,first_line));
    if(TV_H(BBK_DICT_PAGE_AT(state,total_lines))<=1){
        info->nMax=1;
        info->nPage=2;
    }
}

/* The modal window closes the preview and switches IME after obtaining
 * the page but before dispatch. Its caller retains that separate policy.
 * End-scroll consumes the message. Other requests continue to the default
 * procedure, including a zero-distance thumb movement. */
static inline __attribute__((always_inline)) int
dictionary_scroll_request(int window,unsigned state,unsigned code,int requested)
{
    switch(code){
    case BBK_SB_LINEUP:
    case BBK_SB_LINEDOWN:
        native_dictionary_DictViewScroll(window,(int)code,1);
        break;
    case BBK_SB_PAGEUP:
    case BBK_SB_PAGEDOWN:
        native_dictionary_DictViewScroll(window,(int)code-(BBK_SB_PAGEUP-BBK_SB_LINEUP),
                                         TV_H(BBK_DICT_PAGE_AT(state,page_lines)));
        break;
    case BBK_SB_THUMBTRACK:{
        int current;
        native_gui_GetScrollPos(window,BBK_SB_VERT,&current);
        int limit=TV_H(BBK_DICT_PAGE_AT(state,total_lines))-TV_H(BBK_DICT_PAGE_AT(state,page_lines));
        int target=limit>requested ? requested : limit;
        if(current>target)native_dictionary_DictViewScroll(window,BBK_SB_LINEUP,(unsigned)current-target);
        else native_dictionary_DictViewScroll(window,BBK_SB_LINEDOWN,(unsigned)target-current);
        break;
    }
    case BBK_SB_ENDSCROLL:
        return 1;
    }
    return 0;
}
#endif
