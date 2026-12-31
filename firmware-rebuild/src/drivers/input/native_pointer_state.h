/* SPDX-License-Identifier: Apache-2.0
 * The ROM startup record includes 31 trailing bytes. In writable RAM the
 * GAL output template begins at +24 and owns the following 28 of them.
 * Only this prefix may be addressed through the input state object.
 */
#ifndef NATIVE_POINTER_STATE_H
#define NATIVE_POINTER_STATE_H
#include "native_boot_io.h"

struct NativePointerState {
    int last_x,last_y;
    unsigned char key_state,key_tone,backlight,reserved11;
    unsigned short x,y;
    unsigned char threshold,adc9,phase,index;
    unsigned char sampling_mode,reserved21[3];
};
extern volatile struct NativePointerState native_input_pointer_state;

#define INPUT_FIELD(name) \
    _Static_assert(__builtin_offsetof(struct NativePointerState,name)==__builtin_offsetof(struct PointerInput,name) && \
        __builtin_types_compatible_p(__typeof__(((struct NativePointerState *)0)->name), \
                                     __typeof__(((struct PointerInput *)0)->name)),#name)
INPUT_FIELD(last_x);
INPUT_FIELD(last_y);
INPUT_FIELD(key_state);
INPUT_FIELD(key_tone);
INPUT_FIELD(backlight);
INPUT_FIELD(reserved11);
INPUT_FIELD(x);
INPUT_FIELD(y);
INPUT_FIELD(threshold);
INPUT_FIELD(adc9);
INPUT_FIELD(phase);
INPUT_FIELD(index);
INPUT_FIELD(sampling_mode);
#undef INPUT_FIELD
_Static_assert(sizeof(native_input_pointer_state)==24 &&
               BBK_POINTER_RAM+sizeof(native_input_pointer_state)==0x23800c0u,"input/GAL boundary");
#endif
