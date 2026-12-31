/* SPDX-License-Identifier: Apache-2.0 - original R12:R13 normalization ABI. */
#include "native_runtime_soft.h"
#include "native_runtime_flags.h"
SF_BODY(native_soft_normalize64)
{
    /* R12 is the high word. Both initially zero still return via the
     * ordinary PSR path, with R12=0 and R13=40 after the counter wraps. */
    sf_normalized_words n=sf_normalize_words(f->r12,f->r13);
    f->r12=n.word;f->r13=n.count;
    f->psr=(f->psr&~C33_PSR_NZVC)|(n.count?0u:C33_PSR_Z);
}
SF_CPU_ENTRY(native_soft_normalize64,void,(void))
