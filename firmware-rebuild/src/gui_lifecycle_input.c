/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_lifecycle_input.h"
LIFE_FN(native_gui_lifecycle_InitInput)
unsigned native_gui_lifecycle_InitInput(void)
{
    native_gui_lifecycle_InitializeInputDriver();
    native_gui_lifecycle_InputSyncNoop();native_gui_lifecycle_ResetInputState();return 1;
}
LIFE_FN(native_gui_lifecycle_TerminateInput)
void native_gui_lifecycle_TerminateInput(void)
{native_gui_lifecycle_InputSyncNoop();native_gui_lifecycle_ResetInputState();}
LIFE_FN(native_gui_lifecycle_InputSyncNoop)
void native_gui_lifecycle_InputSyncNoop(void){}
LIFE_FN(native_gui_lifecycle_InputPointerInitNoop)
void native_gui_lifecycle_InputPointerInitNoop(void){}
LIFE_FN(native_gui_lifecycle_GetKeyboardState)
const signed char *native_gui_lifecycle_GetKeyboardState(void){return (const signed char*)0x226816c;}
LIFE_FN(native_gui_lifecycle_ResetInputState)
void native_gui_lifecycle_ResetInputState(void)
{
    LIFE_WORD(0x2293388)=50;LIFE_WORD(0x229338c)=300;LIFE_WORD(0x2293384)=300;
    const signed char *keys=LIFE_INPUT->GetKeyboardState();
    native_runtime_memcpy(0x2293374,(unsigned)keys,9);
}
LIFE_FN(native_gui_lifecycle_InitializeInputDriver)
void native_gui_lifecycle_InitializeInputDriver(void)
{
    LIFE_WORD(0x2380068)=0;LIFE_WORD(0x238006c)=0;LIFE_INPUT=(LifecycleInput*)0x2380070;
    native_gui_lifecycle_InputPointerInitNoop();native_gui_lifecycle_InputKeyboardInitialize();
    LIFE_WORD(0x2268150)=0;LIFE_WORD(0x2268168)=0;LIFE_WORD(0x2268158)=0;
    unsigned gc=LIFE_WORD(0x22925bc);
    LIFE_WORD(0x226815c)=LIFE_WORD(gc+12)-2;
    LIFE_WORD(0x2268160)=0;LIFE_WORD(0x2268164)=LIFE_WORD(gc+16)-2;
    native_runtime_memset(0x226816c,0,128);
}
LIFE_FN(native_gui_lifecycle_InputKeyboardInitialize)
void native_gui_lifecycle_InputKeyboardInitialize(void){native_gui_lifecycle_InputTouchReset();}
LIFE_FN(native_gui_lifecycle_InputTouchReset)
void native_gui_lifecycle_InputTouchReset(void)
{
    LIFE_BYTE(0x22681f4)=0;LIFE_BYTE(0x22681f6)=0;LIFE_BYTE(0x22681ec)=0;
    native_gui_lifecycle_InputHardwareReset();
}
LIFE_FN(native_gui_lifecycle_InputHardwareReset)
void native_gui_lifecycle_InputHardwareReset(void)
{
    /* Each expression retains the original ordered byte read/write, including
     * the factor-register read/modify/write at 040285. IRQs must be quiescent
     * in the controlled hardware-input test domain. */
    LIFE_BYTE(0x402c0)&=0xf0;LIFE_BYTE(0x300f02)|=1;
    LIFE_BYTE(0x402d0)&=0xcf;LIFE_BYTE(0x402df)&=0xcf;LIFE_BYTE(0x402d2)&=0xcf;
    LIFE_BYTE(0x300f04)|=1;LIFE_BYTE(0x402ca)&=0xfc;LIFE_BYTE(0x402ce)=15;
    LIFE_BYTE(0x402c7)&=0xf0;LIFE_BYTE(0x402c7)|=10;LIFE_BYTE(0x402cc)|=15;
    LIFE_BYTE(0x402c8)&=0xcf;LIFE_BYTE(0x402c9)|=0x30;
    LIFE_BYTE(0x40270)&=~16u;LIFE_BYTE(0x40277)&=0xf3;LIFE_BYTE(0x40287)|=12;
    LIFE_BYTE(0x40280)|=16;LIFE_BYTE(0x4026c)=0x66;
    LIFE_BYTE(0x40262)&=0xf8;LIFE_BYTE(0x40262)|=6;LIFE_BYTE(0x40275)&=~2u;
    LIFE_BYTE(0x40164)&=~1u;LIFE_BYTE(0x4014d)&=~128u;
    LIFE_BYTE(0x4014d)|=0x70;LIFE_BYTE(0x4014d)|=128;
    LIFE_BYTE(0x40165)=0xea;LIFE_BYTE(0x40164)|=2;
    LIFE_BYTE(0x40292)&=~1u;LIFE_BYTE(0x40269)&=0xf8;LIFE_BYTE(0x40269)|=6;
    LIFE_BYTE(0x40285)|=2;LIFE_BYTE(0x40287)|=12;LIFE_BYTE(0x40280)|=16;
    LIFE_BYTE(0x40270)|=16;LIFE_BYTE(0x40277)|=12;
}
