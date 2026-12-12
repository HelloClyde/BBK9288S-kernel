/* SPDX-License-Identifier: Apache-2.0 - SDK guiIal.h function fields. */
#ifndef GUI_LIFECYCLE_INPUT_H
#define GUI_LIFECYCLE_INPUT_H
#include "gui_lifecycle_internal.h"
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
_Static_assert(sizeof(LifecycleInput)==56 && offsetof(LifecycleInput,GetKeyboardState)==36,"IAL fields");
#define LIFE_INPUT (*(LifecycleInput*volatile*)0x226814c)
void native_gui_lifecycle_InputPointerInitNoop(void);
void native_gui_lifecycle_InputKeyboardInitialize(void);
void native_gui_lifecycle_InputTouchReset(void);
void native_gui_lifecycle_InputHardwareReset(void);
const signed char *native_gui_lifecycle_GetKeyboardState(void);
#endif
