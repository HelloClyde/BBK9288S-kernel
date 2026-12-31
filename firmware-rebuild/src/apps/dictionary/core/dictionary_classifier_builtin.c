/* SPDX-License-Identifier: Apache-2.0 */
/* Ten distinct original complete three-instruction word-output providers.
 * The typed callback's R4 is ignored; its four-byte output is the consumer.
 */
#include "native_dictionary_classifier.h"
#define CLASS_FN(n) __attribute__((noinline,used,section(".c_" #n)))
CLASS_FN(native_dictionary_ClassifyBuiltin0)
void native_dictionary_ClassifyBuiltin0(unsigned *out){*out=0;}
CLASS_FN(native_dictionary_ClassifyBuiltin1)
void native_dictionary_ClassifyBuiltin1(unsigned *out){*out=0;}
CLASS_FN(native_dictionary_ClassifyBuiltin2)
void native_dictionary_ClassifyBuiltin2(unsigned *out){*out=0;}
CLASS_FN(native_dictionary_ClassifyBuiltin3)
void native_dictionary_ClassifyBuiltin3(unsigned *out){*out=0;}
CLASS_FN(native_dictionary_ClassifyBuiltin4)
void native_dictionary_ClassifyBuiltin4(unsigned *out){*out=1;}
CLASS_FN(native_dictionary_ClassifyBuiltin5)
void native_dictionary_ClassifyBuiltin5(unsigned *out){*out=1;}
CLASS_FN(native_dictionary_ClassifyBuiltin6)
void native_dictionary_ClassifyBuiltin6(unsigned *out){*out=0;}
CLASS_FN(native_dictionary_ClassifyBuiltin7)
void native_dictionary_ClassifyBuiltin7(unsigned *out){*out=1;}
CLASS_FN(native_dictionary_ClassifyBuiltin8)
void native_dictionary_ClassifyBuiltin8(unsigned *out){*out=1;}
CLASS_FN(native_dictionary_ClassifyBuiltin9)
void native_dictionary_ClassifyBuiltin9(unsigned *out){*out=1;}
