/* SPDX-License-Identifier: Apache-2.0 */
/* Real C procedure-pointer data, not numeric old ROM pointers. Future whole
 * linker must place this STT_OBJECT40 at22066D8 without ABS overwriting it. */
#include "native_dictionary_classifier.h"
native_dictionary_classifier_method const native_dictionary_classify_methods[10]
 __attribute__((used,aligned(4),section(".cdata_dictionary_classify_methods")))={
    native_dictionary_ClassifyBuiltin0,native_dictionary_ClassifyBuiltin1,
    native_dictionary_ClassifyBuiltin2,native_dictionary_ClassifyBuiltin3,
    native_dictionary_ClassifyBuiltin4,native_dictionary_ClassifyBuiltin5,
    native_dictionary_ClassifyBuiltin6,native_dictionary_ClassifyBuiltin7,
    native_dictionary_ClassifyBuiltin8,native_dictionary_ClassifyBuiltin9
};
