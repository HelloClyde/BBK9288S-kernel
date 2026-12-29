/* SPDX-License-Identifier: Apache-2.0 */
#ifndef GUI_EVENT_INTERNAL_H
#define GUI_EVENT_INTERNAL_H
#include "native_ros_flag_calls.h"
#include "native_system_notice.h"
#include "gui_lifecycle_input.h"
#include "native_runtime_soft.h"
#include "native_runtime_console.h"

#define EVENT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define EVENT_U16(a) (*(volatile unsigned short*)(a))
#define EVENT_I32(a) (*(volatile int*)(a))
#include "native_input_state.h"

/* WaitEvent reports bit flags. The collector encodes key and pointer in
 * the opposite order in its private 28-byte record. */
enum GuiInputFlags {
    BBK_IAL_TIMEOUT=0, BBK_IAL_POINTER=1, BBK_IAL_KEY=2, BBK_IAL_ALARM=4,
    BBK_IAL_UART_RECEIVED=8, BBK_IAL_UART_SENT=16
};
enum GuiInputKind {
    BBK_EVENT_TIMEOUT=0, BBK_EVENT_KEY=1, BBK_EVENT_POINTER=2,
    BBK_EVENT_ALARM=3, BBK_EVENT_UART=4
};
enum GuiInputAction {
    BBK_INPUT_MOVE=0, BBK_INPUT_DOWN=1, BBK_INPUT_UP=2
};
/* Raw button bits belong to the driver. Public mouse messages carry KS
 * state in wParam, while a repeated key ORs the whole mask into lParam. */
enum {
    BBK_IAL_NONE=0, BBK_IAL_RIGHT=1, BBK_IAL_LEFT=4,
    BBK_KS_LEFT=0x1000u, BBK_KS_RIGHT=0x2000u, BBK_KS_BUTTONS=0xf000u,
    BBK_EVENT_MSG_UART=0x7f5, BBK_EVENT_MSG_ALARM=0x7fb
};
_Static_assert(offsetof(NativeGuiInputEvent,type)==0 &&
               offsetof(NativeGuiInputEvent,time)==4 &&
               offsetof(NativeGuiInputEvent,state)==8 &&
               offsetof(NativeGuiInputEvent,action)==12 &&
               offsetof(NativeGuiInputEvent,x)==16 &&
               offsetof(NativeGuiInputEvent,y)==20 &&
               offsetof(NativeGuiInputEvent,buttons)==24,"input event fields");
_Static_assert(offsetof(struct BbkInputHistory,cached)==8 &&
               offsetof(struct BbkInputHistory,key_flags)==36,"repeat cache");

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

/* Individually declared cross-family application/hardware actions. Their
 * return registers are ignored at every call in this event-acquisition body.
 * They are not event-pump fixtures or restored-provider aliases. */
void native_launcher_backend_audio(unsigned);
void native_gui_event_backend_678C8(void);
void native_gui_event_backend_680B8(unsigned);
void native_gui_event_backend_67A02(void);
void native_gui_event_backend_679F8(void);
#endif
