/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_CLASSIFIER_H
#define NATIVE_DICTIONARY_CLASSIFIER_H
#include "native_subsystems.h"
#include "fs_read_queries_abi.h"
typedef void (*native_dictionary_classifier_method)(unsigned *output_word);
extern native_dictionary_classifier_method const native_dictionary_classify_methods[10];
unsigned native_dictionary_ClassifyPath(const char *path,unsigned raw_kind);
unsigned native_dictionary_ClassifyExternalPath(const char *path);
void native_dictionary_ClassifyBuiltin0(unsigned *);
void native_dictionary_ClassifyBuiltin1(unsigned *);
void native_dictionary_ClassifyBuiltin2(unsigned *);
void native_dictionary_ClassifyBuiltin3(unsigned *);
void native_dictionary_ClassifyBuiltin4(unsigned *);
void native_dictionary_ClassifyBuiltin5(unsigned *);
void native_dictionary_ClassifyBuiltin6(unsigned *);
void native_dictionary_ClassifyBuiltin7(unsigned *);
void native_dictionary_ClassifyBuiltin8(unsigned *);
void native_dictionary_ClassifyBuiltin9(unsigned *);
int native_dictionary_ErrorMessage(const char *);
_Static_assert(sizeof(unsigned)==4 && sizeof(native_dictionary_classifier_method)==4 &&
 sizeof(native_dictionary_classify_methods)==40,"actual word output and ten four-byte procedure slots");
#endif
