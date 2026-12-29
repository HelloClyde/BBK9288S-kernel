/* Dictionary query state and provider contracts. */
#ifndef NATIVE_DICTIONARY_QUERY_CONTROLLERS_H
#define NATIVE_DICTIONARY_QUERY_CONTROLLERS_H
#include "native_dictionary_query_lookup.h"

typedef native_dictionary_lookup_view native_dictionary_history_view;
_Static_assert(__builtin_types_compatible_p(native_dictionary_history_view,native_dictionary_lookup_view),"single canonical History/Lookup44");
_Static_assert(sizeof(native_dictionary_history_view)==44 && _Alignof(native_dictionary_history_view)==4 &&
    offsetof(native_dictionary_history_view,parent)==0 && offsetof(native_dictionary_history_view,x1)==4 &&
    offsetof(native_dictionary_history_view,x2)==8 && offsetof(native_dictionary_history_view,y1)==12 &&
    offsetof(native_dictionary_history_view,y2)==16 && offsetof(native_dictionary_history_view,caption)==20 &&
    offsetof(native_dictionary_history_view,row_count)==24 && offsetof(native_dictionary_history_view,rows)==28 &&
    offsetof(native_dictionary_history_view,flags32[3])==35 && offsetof(native_dictionary_history_view,scroll)==36 &&
    offsetof(native_dictionary_history_view,position)==40,"same original History44 offsets");

/* Observed 128-byte result-state prefix at 22f5af4. Unknown bytes are not
 * initialized by this type; each original store remains explicit in C. */
typedef struct native_dictionary_result_view {
    const char *caption;
    unsigned char query[100];
    unsigned state104,opaque108;
    unsigned char byte112,opaque113;
    unsigned short source114;
    unsigned char flag116,flag117,opaque118,flag119;
    unsigned opaque120,word124;
} native_dictionary_result_view;
_Static_assert(sizeof(native_dictionary_result_view)==128,"result-state prefix128");
_Static_assert(offsetof(native_dictionary_result_view,query)==4 &&
               offsetof(native_dictionary_result_view,source114)==114 &&
               offsetof(native_dictionary_result_view,flag117)==117 &&
               offsetof(native_dictionary_result_view,word124)==124,"observed result-state offsets");

int native_dictionary_RunResults(int raw_character);
int native_dictionary_RunHistory(void);
int native_dictionary_SearchResults(native_dictionary_search *);

unsigned dictionary_query_SelectResult(int,native_dictionary_result_view *); /* 204efa8 */
int dictionary_query_DeleteHistory(unsigned,unsigned);          /* 204adaa */
int dictionary_query_RunSearchView(int,native_dictionary_search *); /* 2044750 */
int dictionary_query_RunSearchSelection(native_dictionary_search *); /* 204c05e */

#include "native_gui_text_calls.h"
void native_gui_SetInstantPaint(unsigned);
#endif
