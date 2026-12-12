/* Private original list-key/text contracts. Static draft, not selected. */
#ifndef NATIVE_DICTIONARY_KEY_LIST_H
#define NATIVE_DICTIONARY_KEY_LIST_H
#include "native_dictionary_query_lookup.h"
#include "native_runtime_integer.h"

typedef struct {
    unsigned char source[804];
    unsigned char rendered[100];
    unsigned *rows;
} native_dictionary_list_frame;
_Static_assert(sizeof(native_dictionary_list_frame)==908 &&
    offsetof(native_dictionary_list_frame,rendered)==804 &&
    offsetof(native_dictionary_list_frame,rows)==904,"original list local908");

void native_dictionary_HandleListKey(unsigned,unsigned,unsigned);
void native_dictionary_PopulateList(unsigned,int,int);
unsigned char *native_dictionary_GetListRowText(unsigned char *,unsigned);
int native_dictionary_FormatListText(unsigned char *,const unsigned char *);

/* Actual existing dialog consumer declarations, preserved as private ABI. */
void dictionary_dialog_HandleListKey(unsigned,unsigned,unsigned);
void dictionary_dialog_PopulateList(unsigned,int,int);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_HandleListKey),
    __typeof__(&dictionary_dialog_HandleListKey)),"dialog key consumer ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_PopulateList),
    __typeof__(&dictionary_dialog_PopulateList)),"dialog fill consumer ABI");

/* OPEN ordinary text producer20467D4..2046868. R6 is signed row, R7 is
 * destination, R8/R9 are raw word arguments narrowed to signed16 on entry.
 * Known caller passes800/1. R4 is status/count and is ignored here. No
 * implementation, numeric import, method cast or guessed output is supplied. */
int dictionary_list_ReadText(int,unsigned char *,int,int);
#endif
