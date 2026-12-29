/* Private complete view/state helper contracts; no public SDK slot added. */
#ifndef NATIVE_DICTIONARY_VIEW_SUPPORT_H
#define NATIVE_DICTIONARY_VIEW_SUPPORT_H
#include "native_dictionary_query_controllers.h"
#include "native_gui_messagebox_api.h"
void native_dictionary_InitResultState(unsigned raw_source);
void native_dictionary_InitializeView(native_dictionary_lookup_view *view);
int native_dictionary_ShowMessage(const char *text);
/* Root's separately sealed ordinary SourceControl2 provider, not redefined. */
const char *native_dictionary_SourceName(unsigned raw_kind);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_InitResultState),void (*)(unsigned)),"existing controller state ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_InitializeView),void (*)(native_dictionary_lookup_view *)),"existing Lookup44 ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_InitializeView),void (*)(native_dictionary_history_view *)),"same canonical History44 ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_ShowMessage),int (*)(const char *)),"lookup message ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_ShowMessage),int (*)(const char *)),"history message ABI");
#endif
