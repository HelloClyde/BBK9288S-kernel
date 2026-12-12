/* Private draft only. These declarations have not been selected into a profile. */
#ifndef NATIVE_DICTIONARY_EXTERNAL_SOURCE_DRAFT_H
#define NATIVE_DICTIONARY_EXTERNAL_SOURCE_DRAFT_H
#include "native_dictionary_services.h"
int native_dictionary_OpenExternalSource(const char *,unsigned char);
int native_dictionary_SwapSourceBE16(volatile unsigned char *);
unsigned native_dictionary_ReadSourceBE32(const volatile unsigned char *);
unsigned short native_dictionary_ReadSourceBE16(const volatile unsigned char *);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_OpenExternalSource),
    __typeof__(&dictionary_backend_OpenExternalSource)),"existing exact two-argument external boundary");
#endif
