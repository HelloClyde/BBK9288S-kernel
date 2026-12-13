/* SPDX-License-Identifier: Apache-2.0
 * Complete original49EDE/49F2C/49F58 policies; SourceName is shared C. */
#include "native_dictionary_view_support.h"
#define VIEW_FN(n) __attribute__((used,noinline,section(".c_" #n)))

VIEW_FN(native_dictionary_InitResultState)
void native_dictionary_InitResultState(unsigned raw_source)
{
    volatile native_dictionary_result_view *state=(volatile native_dictionary_result_view *)0x22f5af4u;
    state->state104=0;
    state->word124=DICT_WORD(0x2387498u);
    state->byte112=DICT_BYTE(0x2387b38u);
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
    target->parent=(int)DICT_WORD(0x2387b20u);
    target->x1=0;
    target->y1=0;
    target->x2=(int)(DICT_WORD(0x23806d4u)-1u);
    target->y2=(int)(DICT_WORD(0x23806d8u)-21u);
    /* Caption/count/rows/flags/scroll/position and padding remain untouched. */
}

VIEW_FN(native_dictionary_ShowMessage)
int native_dictionary_ShowMessage(const char *text)
{
    /* Original CALL.D delay sets HWND0, not the current dictionary window. */
    return native_gui_MessageBox(0,(const signed char *)text,(const signed char *)0x2206324u,0x100000u);
}
