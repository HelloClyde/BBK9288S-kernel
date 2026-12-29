/* SPDX-License-Identifier: Apache-2.0
 * Private C33 arithmetic entry contract. PUSHN R14 saves R0..R14 as
 * consecutive words in ascending register order. The return PC stays
 * above that bank. SUB/ADD on SP take word counts, not byte offsets.
 */
#ifndef NATIVE_RUNTIME_REGISTER_FRAME_H
#define NATIVE_RUNTIME_REGISTER_FRAME_H

/* Keep basic asm in the naked entry. The assembler literal is tied
 * to the typed frame below. No parameter or scratch register is used
 * until PUSHN has saved every input. */
#define C33_ARITH_SAVE_WORDS(words) __asm__ volatile("pushn %r14\nsub %sp, " #words "\n")
#define C33_ARITH_SAVE(words) C33_ARITH_SAVE_WORDS(words)
#define C33_ARITH_WORDS(frame) (__builtin_offsetof(frame,r0)/sizeof(unsigned))

#define C33_ARITH_SLOT(frame,reg) \
    _Static_assert(__builtin_offsetof(frame,r##reg)== \
        __builtin_offsetof(frame,r0)+(reg)*sizeof(unsigned), "C33 saved R" #reg)
#define C33_ARITH_LAYOUT(frame,words) \
    _Static_assert(sizeof(unsigned)==4 && __builtin_offsetof(frame,r0)==4*(words) && \
                   sizeof(frame)==4*((words)+15), "C33 arithmetic stack extent"); \
    C33_ARITH_SLOT(frame,0);  C33_ARITH_SLOT(frame,1);  C33_ARITH_SLOT(frame,2); \
    C33_ARITH_SLOT(frame,3);  C33_ARITH_SLOT(frame,4);  C33_ARITH_SLOT(frame,5); \
    C33_ARITH_SLOT(frame,6);  C33_ARITH_SLOT(frame,7);  C33_ARITH_SLOT(frame,8); \
    C33_ARITH_SLOT(frame,9);  C33_ARITH_SLOT(frame,10); C33_ARITH_SLOT(frame,11); \
    C33_ARITH_SLOT(frame,12); C33_ARITH_SLOT(frame,13); C33_ARITH_SLOT(frame,14)

#endif
