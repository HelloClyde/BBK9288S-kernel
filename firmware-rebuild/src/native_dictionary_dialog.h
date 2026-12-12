/* Private recovered dialog contracts. No generic callback erasure. */
#ifndef NATIVE_DICTIONARY_DIALOG_DRAFT_H
#define NATIVE_DICTIONARY_DIALOG_DRAFT_H
#include "native_dictionary_query_lookup.h"
#include "native_launcher_flow.h"

void native_dictionary_BuildLookupWindow(volatile native_gui_main_create *);
int native_dictionary_RunLookupView(native_dictionary_lookup_view *);
int native_dictionary_LookupWindowProc(int,int,unsigned,unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_BuildLookupWindow),__typeof__(&dictionary_query_BuildLookupWindow)),"prior draft builder contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_RunLookupView),__typeof__(&dictionary_query_RunLookupView)),"prior draft modal contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_LookupWindowProc),__typeof__(&dictionary_query_LookupWindowProc)),"prior draft window procedure contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_LookupWindowProc),__typeof__(((native_gui_main_create*)0)->callback)),"real private GUI callback field");

/* Existing selected C providers, declared with their actual private ABI. */
unsigned native_gui_DestroyControl(unsigned);
int native_gui_TextOutLen(int,int,int,const signed char*,int);

/* Named unrecovered ordinary boundaries. R4 ignored where void is used.
 * 2037DC6..2037E48: clears actual queue, returns0/1, R6 window handle. */
unsigned dictionary_dialog_ClearParentQueue(int);
/* 2038FF0..203909E: owner and nested-dialog data pointer; R4 ignored. */
void dictionary_dialog_OpenNested(int,unsigned char *);
/* 204CFBC..204D2A8: window,raw key wp,lp; R4 ignored by callback. */
void dictionary_dialog_HandleListKey(unsigned,unsigned,unsigned);
/* 204D2C2..204D3B2: raw R6 is ignored; R7 position,R8 scroll. */
void dictionary_dialog_PopulateList(unsigned,int,int);
/* 204FB3C..204FB6E: malloc8800 + actual selected native_gui_hw_CopyBytes. */
unsigned dictionary_dialog_AllocateSnapshot(void);
/* 204FB6E..204FBA4: supplied snapshot copied to both real screen buffers. */
void dictionary_dialog_RestoreSnapshot(unsigned);
#endif
