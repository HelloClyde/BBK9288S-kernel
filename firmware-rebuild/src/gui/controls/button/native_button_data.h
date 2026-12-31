/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_BUTTON_DATA_H
#define NATIVE_BUTTON_DATA_H
#include "basic_controls_abi.h"
#include "native_window_fields.h"

/* Only button windows store an allocated ButtonData in control_state.
 * Static controls may store a borrowed icon/bitmap or an owned logfont. */
_Static_assert(sizeof(ButtonData)==8 && offsetof(ButtonData,status)==0 &&
               offsetof(ButtonData,image)==4,"button state and image");
#define BUTTON_DATA_WORD(handle,field) W32((handle),offsetof(ButtonData,field))
#endif
