/* Private Count table2206700 remainder. Count0..3 declarations are borrowed
 * unchanged from the sealed CountMethods4 header; their bodies are not copied. */
#ifndef NATIVE_DICTIONARY_COUNT_REMAINDER_H
#define NATIVE_DICTIONARY_COUNT_REMAINDER_H
#include "native_dictionary_count_methods.h"
void native_dictionary_CountBuiltin4(unsigned *);
void native_dictionary_CountBuiltin5(unsigned *);
void native_dictionary_CountBuiltin6(unsigned *);
void native_dictionary_CountBuiltin7(unsigned *);
void native_dictionary_CountBuiltin8(unsigned *);
void native_dictionary_CountBuiltin9(unsigned *);
extern native_dictionary_count_proc const native_dictionary_count_methods[10];
unsigned native_dictionary_SourceCount(unsigned raw_kind);
_Static_assert(sizeof(native_dictionary_count_methods)==40,"private typed Count10 data");
_Static_assert(__builtin_types_compatible_p(__typeof__(native_dictionary_count_methods),native_dictionary_count_proc const[10]),"Count10 exact pointer array");
#endif
