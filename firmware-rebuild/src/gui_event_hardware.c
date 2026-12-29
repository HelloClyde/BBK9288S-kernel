/* SPDX-License-Identifier: Apache-2.0 */
#include "native_retained_ram.h"
#include "native_key_scan_ram.h"
#include "native_touch_state.h"
#include "native_power_registers.h"
#include "native_pointer_state.h"
#include "gui_event_internal.h"

EVENT_FN(native_gui_event_CalibrateTouch)
unsigned native_gui_event_CalibrateTouch(volatile unsigned char *packet)
{
    /* Raw ADC acquisition is global. The argument is only the destination
     * for calibrated words+6/+8, as verified by the original LD/EXT chain. */
    int delta=(int)native_input_TouchPacket.raw.x-(int)BBK_RETAINED.touch_origin_x;
    sf_u32 single=native_soft_int_to_float(delta);
    single=native_soft_float_div(single,BBK_RETAINED.touch_scale_x_bits);
    sf_u64 wide=native_soft_float_to_double(single);
    wide=native_soft_double_add(wide,0x4054000000000000ULL);
    EVENT_U16((unsigned)packet+6)=(unsigned short)native_soft_double_to_int(wide);
    delta=(int)BBK_RETAINED.touch_origin_y-(int)native_input_TouchPacket.raw.y;
    single=native_soft_int_to_float(delta);
    single=native_soft_float_div(single,BBK_RETAINED.touch_scale_y_bits);
    wide=native_soft_float_to_double(single);
    wide=native_soft_double_add(wide,0x405e000000000000ULL);
    EVENT_U16((unsigned)packet+8)=(unsigned short)native_soft_double_to_int(wide);
    unsigned x=EVENT_U16((unsigned)packet+6),y=EVENT_U16((unsigned)packet+8);
    if(x>32768 || y>32768)return 0;
    return x<=159 && y<=239;
}
EVENT_FN(native_gui_event_ReadTouchCoordinates)
unsigned native_gui_event_ReadTouchCoordinates(unsigned short *output)
{
    if(!(unsigned char)native_gui_event_CalibrateTouch((volatile unsigned char*)&native_input_TouchPacket))return 0;
    /* Read the same volatile packet after calibration. Constructing this
     * typed fixed view here avoids saving its address across the call.
     * Keep the two reads interleaved with the destination stores. */
    const volatile native_input_sample *xy=&TOUCH_FIXED_TouchPacket.calibrated;
    output[0]=xy->x;
    output[1]=xy->y;
    return 1;
}
EVENT_FN(native_gui_event_AcknowledgeTouch)
void native_gui_event_AcknowledgeTouch(void){C33_INTERRUPT.flags[7]=16;C33_INTERRUPT.enable[7]|=16;}
EVENT_FN(native_gui_event_ReadTouchTransition)
unsigned native_gui_event_ReadTouchTransition(unsigned *buttons,int *x,int *y)
{
    unsigned short point[2];
    /* The ISR publishes a full word, but this path reads the low byte on the
     * little-endian controller. High flag bits must not turn a release into a press. */
    const volatile unsigned char *contact=(const volatile unsigned char*)&native_input_activity.contact;
    volatile struct NativePointerState *pointer=&native_input_pointer_state;
    if(!(unsigned char)native_gui_event_ReadTouchCoordinates(point)){
        unsigned char active=*contact;if(active)return 0;
        *buttons=active;*x=pointer->last_x;*y=pointer->last_y;
        pointer->last_x=active;pointer->last_y=active;
    }else if(*contact){
        *x=point[0];*y=point[1];pointer->last_x=point[0];pointer->last_y=point[1];
        *buttons=BBK_IAL_LEFT;return 1;
    }else{
        *buttons=BBK_IAL_NONE;*x=pointer->last_x;*y=pointer->last_y;
        pointer->last_x=0;pointer->last_y=0;
    }
    native_gui_event_AcknowledgeTouch();return 1;
}
EVENT_FN(native_gui_event_FirstClearKeyBit)
unsigned native_gui_event_FirstClearKeyBit(unsigned char bits)
{
    unsigned char index=0;
    for(unsigned i=0;i<=5;++i){unsigned old=bits&1;bits>>=1;if(!old)return (unsigned char)(index+1);++index;}
    return index;
}
EVENT_FN(native_gui_event_ReadKeyCode)
unsigned native_gui_event_ReadKeyCode(unsigned char *key)
{
    unsigned char raw=native_key_scan_code;
    unsigned value=raw==254?7:raw==253?8:native_gui_event_FirstClearKeyBit(raw);
    *key=(unsigned char)value;native_input_activity.key_down=native_key_scan_started;return 1;
}
EVENT_FN(native_gui_event_ReadKeyboard)
unsigned native_gui_event_ReadKeyboard(unsigned char *key)
{native_gui_event_ReadKeyCode(key);return 1;}

__attribute__((used,aligned(4),section(".bss.native_input_activity")))
__typeof__(native_input_activity) native_input_activity;
_Static_assert(sizeof(native_input_activity)==8,"native_input_activity extent");
