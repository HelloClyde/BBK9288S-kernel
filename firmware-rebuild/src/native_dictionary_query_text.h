/* Private text-engine ABI, proved from each original caller/callee pair.
 * This independent draft is not selected or runtime accepted. */
#ifndef NATIVE_DICTIONARY_QUERY_TEXT_H
#define NATIVE_DICTIONARY_QUERY_TEXT_H
#include "fs_read_queries_abi.h"
int native_dictionary_ReadText(int row,unsigned char *output,int raw_capacity,int raw_count);
unsigned native_dictionary_ConsumeText(void);
int native_dictionary_ExpandText(void);
unsigned native_dictionary_ReadTextBits(unsigned raw_count);
int native_dictionary_EmitTextByte(void);
unsigned native_dictionary_ReadTextBit(void);
unsigned native_dictionary_ReadTextOffset(void);
/* Existing C1612 provider2046F4E; declaration only, no duplicate body. */
int native_dictionary_ErrorMessage(const char *text);
/* Future same-type symbol binding for the sealed KeyList4 caller. */
int dictionary_list_ReadText(int,unsigned char *,int,int);
_Static_assert(__builtin_types_compatible_p(__typeof__(&dictionary_list_ReadText),
    __typeof__(&native_dictionary_ReadText)),"same raw-word private text ABI");
_Static_assert(sizeof(int)==4 && sizeof(unsigned)==4 && sizeof(short)==2 &&
    sizeof(void*)==4,"actual C33 widths");
#endif
