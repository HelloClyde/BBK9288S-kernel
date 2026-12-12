/* Private original selector contracts. Draft, not a product selection. */
#ifndef NATIVE_DICTIONARY_SOURCE_SELECTOR_H
#define NATIVE_DICTIONARY_SOURCE_SELECTOR_H
#include "native_dictionary_apps.h"
#include "native_launcher_flow.h"
#include "native_gui_image_area.h"
int native_dictionary_SourceSelectorProc(int,int,unsigned,unsigned);
void native_dictionary_BuildSourceSelector(volatile native_gui_main_create*);
/* The native entry stores only R7.low8. Its raw word contract is shared
 * with the corrected private application declaration; SDK PFUN is unchanged. */
int native_dictionary_SelectSource(int,unsigned);
/* Exact genuine SDK EmptyMessages@0x05C, distinct from ThrowAwayMessages. */
unsigned native_gui_EmptyMessages(int);
/* Reuse the separately recovered Help provider; do not wrap its old entry. */
void native_gui_Help(int,unsigned char*);
#endif
