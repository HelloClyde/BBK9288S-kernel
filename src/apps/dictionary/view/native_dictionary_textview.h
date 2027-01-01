/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_TEXTVIEW_H
#define NATIVE_DICTIONARY_TEXTVIEW_H
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_search_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_viewer.h"
#include "native_gui_control_text.h"
#include "native_gui_ime.h"
#include "native_scroll_services.h"

#define TV_W(a) DICT_WORD(a)
#define TV_B(a) DICT_BYTE(a)
#define TV_H(a) (*(volatile unsigned short *)(unsigned)(a))
#define TV_I(a) ((int)TV_W(a))
#define TV_FONT(a) (*(struct T_GUI_LogFont *volatile *)(unsigned)(a))

enum {
    TV_ROOT=BBK_DICT_HANDLES(text_window), TV_ACTION=BBK_DICT_MODAL(message),
    TV_SNAPSHOT=BBK_DICT_TEXT_RAM(snapshot), TV_VIEW=BBK_DICT_TEXT_RAM(view),
    TV_SAVED_IME=BBK_DICT_TEXT_RAM(saved_ime), TV_RESTORE_IME=BBK_DICT_TEXT_RAM(restore_ime),
    TV_POPUP=BBK_DICT_TEXT_RAM(popup), TV_POPUP_FONT=BBK_DICT_POPUP_RAM(font),
    TV_MAIN_FONT=BBK_DICT_TEXT_RAM(main_font), TV_POPUP_TEXT=BBK_DICT_POPUP_RAM(text),
    TV_LINE_COUNT=BBK_DICT_TEXT_RAM(line_count), TV_LANGUAGE=BBK_DICT_VIEW_ADDR(language)
};
#include "native_gui_window_calls.h"
unsigned native_gui_FontHeight(unsigned);
unsigned native_gui_MoveWindow(int,int,int,int,int,unsigned);
void native_gui_MemToScreen(int,int,int,int);
void native_gui_RectReverse(int,int,int,int,int);
unsigned native_dictionary_DictViewAllocate(int);
void native_dictionary_DictViewRelease(int);
void native_dictionary_DictViewScroll(int,int,unsigned);
void native_dictionary_DictViewReverse(int,int,int,int,int,int,unsigned);
#include "native_dictionary_snapshot.h"

int native_dictionary_TextViewProc(int,int,unsigned,unsigned);
int native_dictionary_PreviewProc(int,int,unsigned,unsigned);
int native_dictionary_CreatePreview(int);
void native_dictionary_LookupPreview(int,int,int,const char *);
void native_dictionary_OpenTextIme(int);
unsigned native_dictionary_ClassifyTextPair(const unsigned char *);
void native_dictionary_PaintTextView(int,int);
void native_dictionary_LayoutTextView(int,int,int *,int *);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_TextViewProc),native_proc4) &&
               __builtin_types_compatible_p(__typeof__(&native_dictionary_PreviewProc),native_proc4),
               "both original typed window callbacks");
#endif

