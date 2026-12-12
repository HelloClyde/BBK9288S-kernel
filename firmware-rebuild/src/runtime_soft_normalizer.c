/* SPDX-License-Identifier: Apache-2.0 - original R12:R13 normalization ABI. */
#include "native_runtime_soft.h"
SF_BODY(native_soft_normalize64)
{
    sf_normalized_words n=sf_normalize_words(f->r12,f->r13);
    f->r12=n.word;f->r13=n.count;
    f->psr=(f->psr&~15u)|(n.count?0u:2u);
}
SF_CPU_ENTRY(native_soft_normalize64,void,(void))
