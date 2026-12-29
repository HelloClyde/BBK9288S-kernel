/* SPDX-License-Identifier: Apache-2.0 - original R12:R13 normalization ABI. */
#include "native_runtime_soft.h"
#include "native_runtime_flags.h"
SF_BODY(native_soft_normalize64)
{
    sf_normalized_words n=sf_normalize_words(f->r12,f->r13);
    f->r12=n.word;f->r13=n.count;
    f->psr=(f->psr&~C33_PSR_NZVC)|(n.count?0u:C33_PSR_Z);
}
SF_CPU_ENTRY(native_soft_normalize64,void,(void))
