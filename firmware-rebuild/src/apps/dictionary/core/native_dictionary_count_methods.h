/* Private table2206700 callback contracts; no SDK FS slot invented. */
#ifndef NATIVE_DICTIONARY_COUNT_METHODS_DRAFT_H
#define NATIVE_DICTIONARY_COUNT_METHODS_DRAFT_H
#include "fs_mutation_abi.h"
#include "fs_read_queries_abi.h"
typedef void (*native_dictionary_count_proc)(unsigned *output_word);
void native_dictionary_CountBuiltin0(unsigned *);
void native_dictionary_CountBuiltin1(unsigned *);
void native_dictionary_CountBuiltin2(unsigned *);
void native_dictionary_CountBuiltin3(unsigned *);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_CountBuiltin0),native_dictionary_count_proc),"exact count0 callback");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_CountBuiltin1),native_dictionary_count_proc),"exact count1 callback");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_CountBuiltin2),native_dictionary_count_proc),"exact count2 callback");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_CountBuiltin3),native_dictionary_count_proc),"exact count3 callback");
#endif
