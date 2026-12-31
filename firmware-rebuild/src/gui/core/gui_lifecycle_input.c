/* SPDX-License-Identifier: Apache-2.0 */
#include "native_key_scan_ram.h"
#include "native_key_scan_hw.h"
#include "native_input_state.h"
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
const signed char *native_gui_lifecycle_GetKeyboardState(void){return (const signed char*)native_gui_live_input.keys;}
LIFE_FN(native_gui_lifecycle_ResetInputState)
void native_gui_lifecycle_ResetInputState(void)
{
    native_gui_input_repeat.interval=50;native_gui_input_repeat.next=300;native_gui_input_repeat.delay=300;
    const signed char *keys=native_gui_input_driver_pointer->GetKeyboardState();
    native_runtime_memcpy((unsigned)native_gui_input_previous_keys,(unsigned)keys,BBK_GUI_KEY_COUNT);
}
LIFE_FN(native_gui_lifecycle_InitializeInputDriver)
void native_gui_lifecycle_InitializeInputDriver(void)
{
    native_input_activity.contact=0;
    native_input_activity.key_down=0;
    native_gui_input_driver_pointer=(LifecycleInput*)BBK_IAL_DEFAULT_ADDR;
    native_gui_lifecycle_InputPointerInitNoop();native_gui_lifecycle_InputKeyboardInitialize();
    native_gui_live_input.x=0;native_gui_live_input.buttons=0;native_gui_live_input.left=0;
    /* The GAL dimensions are sampled after keyboard initialization. */
    _Static_assert(offsetof(GALPrefix,width)==12 && offsetof(GALPrefix,height)==16,"GAL dimensions");
    volatile GALPrefix *output=native_gui_gal_output;
    native_gui_live_input.right=(unsigned)output->width-2u;
    native_gui_live_input.top=0;native_gui_live_input.bottom=(unsigned)output->height-2u;
    native_runtime_memset((unsigned)native_gui_live_input.keys,0,BBK_GUI_KEYS);
}
LIFE_FN(native_gui_lifecycle_InputKeyboardInitialize)
void native_gui_lifecycle_InputKeyboardInitialize(void){native_gui_lifecycle_InputTouchReset();}
LIFE_FN(native_gui_lifecycle_InputTouchReset)
void native_gui_lifecycle_InputTouchReset(void)
{
    native_key_scan_started=0;native_key_scan_stable=0;native_key_scan_code=0;
    native_gui_lifecycle_InputHardwareReset();
}
LIFE_FN(native_gui_lifecycle_InputHardwareReset)
void native_gui_lifecycle_InputHardwareReset(void)
{
    /* Each expression retains the original ordered byte read/write, including
     * the factor-register read/modify/write at 040285. IRQs must be quiescent
     * in the controlled hardware-input test domain. */
    C33_PORTS.select[0]&=0xf0;BBK_ADC_GATE|=1;
    C33_PORTS.pins[0]&=0xcf;C33_PORTS.pins[15]&=0xcf;C33_PORTS.pins[2]&=0xcf;
    BBK_BOARD_POWER[4]|=1;C33_PORTS.select[10]&=0xfc;C33_PORTS.select[14]=15;
    C33_PORTS.select[7]&=0xf0;C33_PORTS.select[7]|=10;C33_PORTS.select[12]|=15;
    C33_PORTS.select[8]&=0xcf;C33_PORTS.select[9]|=0x30;
    C33_INTERRUPT.enable[0]&=~BBK_WAKE_BANK0;
    C33_INTERRUPT.enable[7]&=~BBK_WAKE_BANK7;
    C33_INTERRUPT.flags[7]|=BBK_WAKE_BANK7;
    C33_INTERRUPT.flags[0]|=BBK_WAKE_BANK0;
    C33_INTERRUPT.priority[12]=0x66;
    C33_INTERRUPT.priority[2]&=0xf8;
    C33_INTERRUPT.priority[2]|=6;
    C33_INTERRUPT.enable[5]&=~BBK_SCAN_IRQ;
    BBK_SCAN_TIMER.control&=~C33_T8_RUN;
    C33_CLOCKS[13]&=~128u;
    C33_CLOCKS[13]|=0x70;C33_CLOCKS[13]|=128;
    BBK_SCAN_TIMER.reload=BBK_SCAN_RELOAD;
    BBK_SCAN_TIMER.control|=C33_T8_PRESET;
    C33_INTERRUPT.route[2]&=~1u;C33_INTERRUPT.priority[9]&=0xf8;C33_INTERRUPT.priority[9]|=6;
    C33_INTERRUPT.flags[5]|=BBK_SCAN_IRQ;
    C33_INTERRUPT.flags[7]|=BBK_WAKE_BANK7;
    C33_INTERRUPT.flags[0]|=BBK_WAKE_BANK0;
    C33_INTERRUPT.enable[0]|=BBK_WAKE_BANK0;
    C33_INTERRUPT.enable[7]|=BBK_WAKE_BANK7;
}
