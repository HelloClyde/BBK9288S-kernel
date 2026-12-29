/* Private recovered dialog contracts. No generic callback erasure. */
#ifndef NATIVE_DICTIONARY_DIALOG_DRAFT_H
#define NATIVE_DICTIONARY_DIALOG_DRAFT_H
#include "native_dictionary_query_lookup.h"
#include "native_launcher_flow.h"

void native_dictionary_BuildLookupWindow(volatile native_gui_main_create *);
int native_dictionary_RunLookupView(native_dictionary_lookup_view *);
int native_dictionary_LookupWindowProc(int,int,unsigned,unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_BuildLookupWindow),void (*)(volatile native_gui_main_create *)),"lookup builder contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_RunLookupView),int (*)(native_dictionary_lookup_view *)),"lookup modal contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_LookupWindowProc),int (*)(int,int,unsigned,unsigned)),"lookup window procedure contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_LookupWindowProc),__typeof__(((native_gui_main_create*)0)->callback)),"real private GUI callback field");

/* Existing selected C providers, declared with their actual private ABI. */
#include "native_gui_window_calls.h"
#include "native_gui_text_calls.h"

#include "native_dictionary_key_list.h"
#include "native_dictionary_snapshot.h"
#include "native_gui_message_calls.h"
#include "native_gui_help.h"
#endif
