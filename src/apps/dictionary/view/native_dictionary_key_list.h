/* Private list-key and text contracts shared by the lookup window and list. */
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

void native_dictionary_HandleListKey(unsigned window,unsigned wp,unsigned lp);
void native_dictionary_PopulateList(unsigned unused_window,int position,int scroll);
unsigned char *native_dictionary_GetListRowText(unsigned char *,unsigned);
int native_dictionary_FormatListText(unsigned char *,const unsigned char *);
#endif
