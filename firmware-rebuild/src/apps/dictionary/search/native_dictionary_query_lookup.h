/* Private dictionary lookup view and controller ABI. */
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
    int (*)(void)),"existing zero-argument lookup entry");
#endif
