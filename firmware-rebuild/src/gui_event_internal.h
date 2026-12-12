/* SPDX-License-Identifier: Apache-2.0 */
#ifndef GUI_EVENT_INTERNAL_H
#define GUI_EVENT_INTERNAL_H
#include "gui_lifecycle_input.h"
#include "native_runtime_soft.h"
#include "native_runtime_console.h"

#define EVENT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define EVENT_U16(a) (*(volatile unsigned short*)(a))
#define EVENT_I32(a) (*(volatile int*)(a))
typedef struct {
    int type;
    unsigned time,state;
    int action,x,y;
    unsigned buttons;
} NativeGuiInputEvent;
_Static_assert(sizeof(NativeGuiInputEvent)==28,"original 28-byte event");

unsigned native_gui_event_Enqueue(native_addr32,const native_message*);
void native_gui_event_Convert(native_addr32,int);
int native_gui_event_Collect(int,NativeGuiInputEvent*);
int native_gui_event_MouseState(int*,int*,unsigned*);
unsigned native_gui_event_PollTimer(void);
unsigned native_gui_event_AlarmValue(void);
int native_gui_ial_UpdateMouse(void),native_gui_ial_GetMouseX(void),native_gui_ial_GetMouseY(void);
int native_gui_ial_GetMouseButton(void),native_gui_ial_UpdateKeyboard(void);
void native_gui_ial_SetMouseXY(int,int),native_gui_ial_SetMouseRange(int,int,int,int);
void native_gui_ial_SuspendMouse(void),native_gui_ial_ResumeMouse(void);
void native_gui_ial_SuspendKeyboard(void),native_gui_ial_ResumeKeyboard(void),native_gui_ial_SetLeds(unsigned);
int native_gui_ial_WaitEvent(unsigned);
unsigned native_gui_event_ReadTouchTransition(unsigned*,int*,int*);
unsigned native_gui_event_ReadTouchCoordinates(unsigned short*);
unsigned native_gui_event_CalibrateTouch(volatile unsigned char*);
void native_gui_event_AcknowledgeTouch(void);
unsigned native_gui_event_ReadKeyboard(unsigned char*),native_gui_event_ReadKeyCode(unsigned char*);
unsigned native_gui_event_FirstClearKeyBit(unsigned char);
void native_gui_event_KeyboardNoop(void);

int native_ros_twai_flg(volatile unsigned*,int,unsigned,unsigned,int);
int native_ros_clr_flg(int,unsigned);
int native_ros_trcv_msg(volatile native_addr32*,int,int);

/* Individually declared cross-family application/hardware actions. Their
 * return registers are ignored at every call in this event-acquisition body.
 * They are not event-pump fixtures or restored-provider aliases. */
void native_launcher_backend_audio(unsigned);
void native_gui_event_backend_62D26(native_addr32);
void native_gui_event_backend_678C8(void);
void native_gui_event_backend_680B8(unsigned);
void native_gui_event_backend_67A02(void);
void native_gui_event_backend_679F8(void);
#endif
