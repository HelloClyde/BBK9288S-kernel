/* Private draft: main policy is C; the named business providers remain open. */
#ifndef NATIVE_DICTIONARY_QUERY_LOOKUP_DRAFT_H
#define NATIVE_DICTIONARY_QUERY_LOOKUP_DRAFT_H
#include "native_dictionary_services.h"

typedef struct native_dictionary_lookup_view {
    int parent;
    int x1,x2,y1,y2;
    const char *caption;
    unsigned short row_count;
    unsigned char opaque26[2];
    unsigned *rows;
    unsigned char flags32[4];
    int scroll;
    int position;
} native_dictionary_lookup_view;
_Static_assert(sizeof(native_dictionary_lookup_view)==44 &&
    offsetof(native_dictionary_lookup_view,parent)==0 &&
    offsetof(native_dictionary_lookup_view,caption)==20 &&
    offsetof(native_dictionary_lookup_view,row_count)==24 &&
    offsetof(native_dictionary_lookup_view,rows)==28 &&
    offsetof(native_dictionary_lookup_view,flags32)==32 &&
    offsetof(native_dictionary_lookup_view,scroll)==36 &&
    offsetof(native_dictionary_lookup_view,position)==40,"observed original lookup44");

int native_dictionary_RunLookup(void);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_RunLookup),
    __typeof__(&dictionary_backend_RunLookup)),"existing zero-argument lookup entry");

/* Existing unrecovered RunResults is already declared int(int) in apps.h.
 * Its original2047C8A stores R6.low16; this caller supplies a zero-extended
 * U16 message argument. Do not invent an incompatible second declaration. */
/* 020484E0..020489FC: R6 raw row value, R7 signed16 mode; status in R4. */
int dictionary_query_RunDetail(unsigned,int);
/* 02049F2C..02049F58: only R6 pointer is read; caller discards R4. */
void dictionary_query_InitializeView(native_dictionary_lookup_view *);
/* 02049F58..02049F70: MessageBox helper; its int result is ignored. */
int dictionary_query_ShowMessage(const char *);
/* 0204ADAA..0204AE92: absolute row selection, byte action; int status. */
int dictionary_query_ApplyListAction(int,unsigned char);
/* 0204CA8A..0204CB0A: R6 is ignored by the current original body; R7/R8
 * select byte kind/subsource. Built-in methods write a byte output status. */
unsigned dictionary_query_ConfigureSource(const char *,unsigned,unsigned);
/* 0204CB9C..0204CBC2: U32 count, either via private table or external data. */
unsigned dictionary_query_SourceCount(unsigned);
/* 0204CBCA..0204CBE6: data pointer; never a procedure pointer. */
const char *dictionary_query_SourceName(unsigned);
/* 0204D7B8..0204D86A: real modal GUI loop, return scroll+position. */
int dictionary_query_RunLookupView(native_dictionary_lookup_view *);
/* 02058D7A..02058DEE: raw U32 row values, third arg unused, U8 capacity;
 * byte count is capped at100, missing file returns0. */
unsigned char dictionary_query_ReadSavedRows(unsigned char,unsigned *,unsigned,unsigned char);

/* Catalog declarations, not implementations or registered callbacks here.
 * 0204D750..0204D7B8 stores the real SDK main-window callback at field24. */
void dictionary_query_BuildLookupWindow(volatile native_gui_main_create *);
/* 0204D3B2..0204D750: genuine GUI window procedure, not an erased int4 hook. */
int dictionary_query_LookupWindowProc(int,int,unsigned,unsigned);
#endif
