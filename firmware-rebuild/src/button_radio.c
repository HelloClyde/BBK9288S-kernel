/* Native group search uses previous-sibling212 until an explicit GROUP bit. */
#include "basic_controls_abi.h"
FN(native_gui_button_ClearRadioGroup)
u32 native_gui_button_ClearRadioGroup(u32 control)
{
    unsigned style=W32(control,36),type=style&15;u32 first=control;
    if(control && !(style&0x20000u)){
        u32 previous=control;
        for(;;){previous=W32(previous,212);first=previous;if(!previous || (W32(previous,36)&0x20000u))break;}
    }
    for(u32 current=first;current;){
        if((W32(current,36)&15)==type && current!=control){u32 state=W32(current,112);W32(state,0)=W32(state,0)&~1u;native_gui_InvalidateRect(current,0,0);}
        current=W32(current,208);if(!current || (W32(current,36)&0x20000u))break;
    }
    return W32(control,124);
}
