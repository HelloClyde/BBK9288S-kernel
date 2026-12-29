/* SPDX-License-Identifier: Apache-2.0
 * Original 020489fc takes a 548-byte record immediately after the return
 * address. The four unused words occupy R6..R9. The pinned C33 ABI therefore
 * places the by-value fifth argument at entry SP+4, as the raw caller did.
 * Modern callers can keep passing a record pointer to the shared helper. */
#include "native_dictionary_viewer.h"

__attribute__((used,noinline,section(".c_native_dictionary_RestoreStackRecord")))
unsigned native_dictionary_RestoreStackRecord(unsigned unused6,unsigned unused7,
                                               unsigned unused8,unsigned unused9,
                                               native_dictionary_viewer_record record)
{
    (void)unused6;
    (void)unused7;
    (void)unused8;
    (void)unused9;
    return native_dictionary_RestoreViewerRecord(&record);
}
