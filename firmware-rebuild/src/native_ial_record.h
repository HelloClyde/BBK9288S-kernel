/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_NATIVE_IAL_RECORD_H
#define BBK_NATIVE_IAL_RECORD_H
#include <stddef.h>
#include "native_input_state.h"
#ifdef GUI_LIFECYCLE_USE_SDK_IAL_TYPES
typedef T_IAL_Input LifecycleInput;
#else
typedef struct {
    int (*UpdateMouse)(void),(*GetMouseX)(void),(*GetMouseY)(void);
    void (*SetMouseXY)(int,int);
    int (*GetMouseButton)(void);
    void (*SetMouseRange)(int,int,int,int),(*SuspendMouse)(void),(*ResumeMouse)(void);
    int (*UpdateKeyboard)(void);
    const signed char *(*GetKeyboardState)(void);
    void (*SuspendKeyboard)(void),(*ResumeKeyboard)(void),(*SetLeds)(unsigned);
    int (*WaitEvent)(unsigned);
} LifecycleInput;
#endif
/* Both the live driver selection and its callback slots may be replaced
 * between input calls. Keep the individual loads in driver order. */
extern volatile LifecycleInput *volatile native_gui_input_driver_pointer;
_Static_assert(sizeof(native_gui_input_driver_pointer)==4,"input driver pointer width");
/* The driver pointer immediately precedes the live input state. The
 * callback record is in the initialized RAM image, not in that state. */
#define BBK_IAL_CURRENT_ADDR (BBK_GUI_DEVICE_ADDR(x)-sizeof(LifecycleInput*))
#define BBK_IAL_DEFAULT_ADDR 0x2380070u
_Static_assert(BBK_IAL_CURRENT_ADDR==0x226814cu && sizeof(LifecycleInput)==56,
               "GUI input device ABI");
#define IAL_FIELD_AT(field,offset) \
    _Static_assert(offsetof(LifecycleInput,field)==(offset),"IAL slot " #field)
IAL_FIELD_AT(UpdateMouse,0);
IAL_FIELD_AT(GetMouseX,4);
IAL_FIELD_AT(GetMouseY,8);
IAL_FIELD_AT(SetMouseXY,12);
IAL_FIELD_AT(GetMouseButton,16);
IAL_FIELD_AT(SetMouseRange,20);
IAL_FIELD_AT(SuspendMouse,24);
IAL_FIELD_AT(ResumeMouse,28);
IAL_FIELD_AT(UpdateKeyboard,32);
IAL_FIELD_AT(GetKeyboardState,36);
IAL_FIELD_AT(SuspendKeyboard,40);
IAL_FIELD_AT(ResumeKeyboard,44);
IAL_FIELD_AT(SetLeds,48);
IAL_FIELD_AT(WaitEvent,52);
#undef IAL_FIELD_AT
_Static_assert(__builtin_types_compatible_p(__typeof__(((LifecycleInput*)0)->GetMouseX),int(*)(void)) &&
               __builtin_types_compatible_p(__typeof__(((LifecycleInput*)0)->GetMouseY),int(*)(void)),
               "mouse coordinates are signed");
#endif
