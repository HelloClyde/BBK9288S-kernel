/* Private selector interface shared by dictionary lookup and search. */
#ifndef NATIVE_DICTIONARY_SOURCE_SELECTOR_H
#define NATIVE_DICTIONARY_SOURCE_SELECTOR_H
#include "native_dictionary_apps.h"
#include "native_launcher_flow.h"
#include "native_gui_image_area.h"
int native_dictionary_SourceSelectorProc(int,int,unsigned,unsigned);
void native_dictionary_BuildSourceSelector(volatile native_gui_main_create*);
/* Both callers pass R7 as a word. The selector stores its low byte. */
typedef int native_dictionary_select_call(int parent,unsigned raw_source);
native_dictionary_select_call native_dictionary_SelectSource;
/* Exact genuine SDK EmptyMessages@0x05C, distinct from ThrowAwayMessages. */
#include "native_gui_message_calls.h"
/* Reuse the separately recovered Help provider; do not wrap its old entry. */
#include "native_gui_help.h"
#endif
