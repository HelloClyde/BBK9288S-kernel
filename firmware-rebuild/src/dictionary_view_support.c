/* SPDX-License-Identifier: Apache-2.0
 * Complete original49EDE/49F2C/49F58 policies; SourceName is shared C. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_query_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_view_support.h"
#define VIEW_FN(n) __attribute__((used,noinline,section(".c_" #n)))

VIEW_FN(native_dictionary_InitResultState)
void native_dictionary_InitResultState(unsigned raw_source)
{
    volatile native_dictionary_result_view *state=(volatile native_dictionary_result_view *)BBK_DICT_CURRENT_RESULT;
    state->state104=0;
    state->word124=DICT_WORD(BBK_DICT_ROWS_ADDR(entry_count));
    state->byte112=DICT_BYTE(BBK_DICT_NAV_ADDR(field_7b38));
    state->source114=(unsigned short)raw_source;
    state->flag116=1;
    state->flag117=1;
    state->flag119=0;
    /* Kind is loaded at this point, after the preceding original writes. */
    state->caption=native_dictionary_SourceName(DICT_KIND);
}

VIEW_FN(native_dictionary_InitializeView)
void native_dictionary_InitializeView(native_dictionary_lookup_view *view)
{
    volatile native_dictionary_lookup_view *target=view;
    target->parent=(int)DICT_WORD(BBK_DICT_NAV_ADDR(ui.window));
    target->x1=0;
    target->y1=0;
    target->x2=(int)(DICT_WORD(BBK_SCREEN_WIDTH_ADDR)-1u);
    target->y2=(int)(DICT_WORD(BBK_SCREEN_HEIGHT_ADDR)-21u);
    /* Caption/count/rows/flags/scroll/position and padding remain untouched. */
}

VIEW_FN(native_dictionary_ShowMessage)
int native_dictionary_ShowMessage(const char *text)
{
    /* Original CALL.D delay sets HWND0, not the current dictionary window. */
    return native_gui_MessageBox(0,(const signed char *)text,(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000u);
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_current_result")))
__typeof__(native_dictionary_current_result) native_dictionary_current_result;
_Static_assert(sizeof(native_dictionary_current_result)==128,"native_dictionary_current_result extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_related_list")))
__typeof__(native_dictionary_related_list) native_dictionary_related_list;
_Static_assert(sizeof(native_dictionary_related_list)==44,"native_dictionary_related_list extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_active_record")))
__typeof__(native_dictionary_active_record) native_dictionary_active_record;
_Static_assert(sizeof(native_dictionary_active_record)==40,"native_dictionary_active_record extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_current_event")))
__typeof__(native_dictionary_current_event) native_dictionary_current_event;
_Static_assert(sizeof(native_dictionary_current_event)==28,"native_dictionary_current_event extent");

__attribute__((used,aligned(2),section(".bss.native_dictionary_viewer_mode")))
__typeof__(native_dictionary_viewer_mode) native_dictionary_viewer_mode;
_Static_assert(sizeof(native_dictionary_viewer_mode)==2,"native_dictionary_viewer_mode extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_voice_index")))
__typeof__(native_dictionary_voice_index) native_dictionary_voice_index;
_Static_assert(sizeof(native_dictionary_voice_index)==64,"native_dictionary_voice_index extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_help_text")))
__typeof__(native_dictionary_help_text) native_dictionary_help_text;
_Static_assert(sizeof(native_dictionary_help_text)==4,"native_dictionary_help_text extent");

__attribute__((used,aligned(1),section(".bss.native_dictionary_active_subsource")))
__typeof__(native_dictionary_active_subsource) native_dictionary_active_subsource;
_Static_assert(sizeof(native_dictionary_active_subsource)==1,"native_dictionary_active_subsource extent");
