#ifndef NATIVE_DICTIONARY_SOURCE_CONTROL_H
#define NATIVE_DICTIONARY_SOURCE_CONTROL_H
#include "native_dictionary_configure.h"
/* Private word parameters: the original suppliers perform low-byte loads. */
unsigned native_dictionary_ConfigureSource(const char *,unsigned,unsigned);
const char *native_dictionary_SourceName(unsigned);
#endif
