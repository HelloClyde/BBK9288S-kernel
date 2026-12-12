/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_event_internal.h"

EVENT_FN(native_gui_event_CalibrateTouch)
unsigned native_gui_event_CalibrateTouch(volatile unsigned char *packet)
{
    /* Raw ADC acquisition is global. The argument is only the destination
     * for calibrated words+6/+8, as verified by the original LD/EXT chain. */
    int delta=(int)EVENT_U16(0x229230e)-(int)EVENT_U16(0x3fcc);
    sf_u32 single=native_soft_int_to_float(delta);
    single=native_soft_float_div(single,LIFE_WORD(0x3fd0));
    sf_u64 wide=native_soft_float_to_double(single);
    wide=native_soft_double_add(wide,0x4054000000000000ULL);
    EVENT_U16((unsigned)packet+6)=(unsigned short)native_soft_double_to_int(wide);
    delta=(int)EVENT_U16(0x3fce)-(int)EVENT_U16(0x2292310);
    single=native_soft_int_to_float(delta);
    single=native_soft_float_div(single,LIFE_WORD(0x3fd4));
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
    if(!(unsigned char)native_gui_event_CalibrateTouch((volatile unsigned char*)0x229230c))return 0;
    output[0]=EVENT_U16(0x2292312);output[1]=EVENT_U16(0x2292314);return 1;
}
EVENT_FN(native_gui_event_AcknowledgeTouch)
void native_gui_event_AcknowledgeTouch(void){LIFE_BYTE(0x40287)=16;LIFE_BYTE(0x40277)|=16;}
EVENT_FN(native_gui_event_ReadTouchTransition)
unsigned native_gui_event_ReadTouchTransition(unsigned *buttons,int *x,int *y)
{
    unsigned short point[2];
    if(!(unsigned char)native_gui_event_ReadTouchCoordinates(point)){
        unsigned char active=LIFE_BYTE(0x2380068);if(active)return 0;
        *buttons=active;*x=EVENT_I32(0x23800a8);*y=EVENT_I32(0x23800ac);
        EVENT_I32(0x23800a8)=active;EVENT_I32(0x23800ac)=active;
    }else if(LIFE_BYTE(0x2380068)){
        *x=point[0];*y=point[1];EVENT_I32(0x23800a8)=point[0];EVENT_I32(0x23800ac)=point[1];
        *buttons=4;return 1;
    }else{
        *buttons=0;*x=EVENT_I32(0x23800a8);*y=EVENT_I32(0x23800ac);
        EVENT_I32(0x23800a8)=0;EVENT_I32(0x23800ac)=0;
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
    unsigned char raw=LIFE_BYTE(0x22681ec);
    unsigned value=raw==254?7:raw==253?8:native_gui_event_FirstClearKeyBit(raw);
    *key=(unsigned char)value;LIFE_WORD(0x238006c)=LIFE_BYTE(0x22681f4);return 1;
}
EVENT_FN(native_gui_event_ReadKeyboard)
unsigned native_gui_event_ReadKeyboard(unsigned char *key)
{native_gui_event_ReadKeyCode(key);return 1;}
