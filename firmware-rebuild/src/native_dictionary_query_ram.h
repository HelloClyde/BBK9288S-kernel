/* SPDX-License-Identifier: Apache-2.0
 * Reuse the actual private ABI types for the fixed result state,
 * related article list and active source record. No ownership is
 * asserted for the unclassified gap after the result-state prefix.
 */
#ifndef NATIVE_DICTIONARY_QUERY_RAM_H
#define NATIVE_DICTIONARY_QUERY_RAM_H
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_configure.h"
extern volatile native_dictionary_result_view native_dictionary_current_result;
extern volatile native_dictionary_lookup_view native_dictionary_related_list;
extern volatile native_dictionary_source_record native_dictionary_active_record;
#define BBK_DICT_CURRENT_RESULT 0x22f5af4u
#define BBK_DICT_RESULT_FIELD(m) (BBK_DICT_CURRENT_RESULT+__builtin_offsetof(native_dictionary_result_view,m))
#define BBK_DICT_RELATED_LIST 0x22f5bb8u
#define BBK_DICT_ACTIVE_RECORD 0x22f5be4u
#define BBK_DICT_RECORD_FIELD(m) (BBK_DICT_ACTIVE_RECORD+__builtin_offsetof(native_dictionary_source_record,m))
_Static_assert(sizeof(native_dictionary_current_result)==128 && BBK_DICT_RESULT_FIELD(query)==0x22f5af8u &&
               BBK_DICT_RESULT_FIELD(source114)==0x22f5b66u && BBK_DICT_RESULT_FIELD(flag117)==0x22f5b69u,
               "current query flags");
_Static_assert(sizeof(native_dictionary_related_list)==44 && BBK_DICT_RELATED_LIST+sizeof(native_dictionary_related_list)==BBK_DICT_ACTIVE_RECORD,
               "related article list");
_Static_assert(sizeof(native_dictionary_active_record)==40 && BBK_DICT_RECORD_FIELD(word24)==0x22f5bfcu &&
               BBK_DICT_ACTIVE_RECORD+sizeof(native_dictionary_active_record)==0x22f5c0cu,"word count and next event");
#endif
