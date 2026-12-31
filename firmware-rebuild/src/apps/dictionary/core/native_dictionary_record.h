/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_RECORD_H
#define NATIVE_DICTIONARY_RECORD_H
typedef struct native_dictionary_viewer_record {
    unsigned char kind,opaque1;
    unsigned short line;
    char path[520];
    unsigned text524,format528,row532,count536;
    unsigned char opaque540[4];
    unsigned cursor544;
} native_dictionary_viewer_record;
_Static_assert(sizeof(native_dictionary_viewer_record)==548 &&
 __builtin_offsetof(native_dictionary_viewer_record,line)==2 &&
 __builtin_offsetof(native_dictionary_viewer_record,path)==4 &&
 __builtin_offsetof(native_dictionary_viewer_record,text524)==524 &&
 __builtin_offsetof(native_dictionary_viewer_record,format528)==528 &&
 __builtin_offsetof(native_dictionary_viewer_record,row532)==532 &&
 __builtin_offsetof(native_dictionary_viewer_record,count536)==536 &&
 __builtin_offsetof(native_dictionary_viewer_record,cursor544)==544,"actual record548 with untouched gaps");
#endif
