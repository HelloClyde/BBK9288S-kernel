/* Walk previous siblings to find the start of this radio group. */
#include "native_button_data.h"
#include "native_button_progress_protocol.h"
FN(native_gui_button_ClearRadioGroup)
u32 native_gui_button_ClearRadioGroup(u32 control)
{
    unsigned style=GUI_WINDOW_WORD(control,style),type=style&BBK_STY_BTN_TYPEMASK;u32 first=control;
    if(control && !(style&BBK_WS_GROUP)){
        u32 previous=control;
        for(;;){
            previous=GUI_WINDOW_WORD(previous,link.control.previous);
            first=previous;
            if(!previous || (GUI_WINDOW_WORD(previous,style)&BBK_WS_GROUP))break;
        }
    }
    for(u32 current=first;current;){
        if((GUI_WINDOW_WORD(current,style)&BBK_STY_BTN_TYPEMASK)==type && current!=control){
            u32 state=GUI_WINDOW_WORD(current,control_state);
            BUTTON_DATA_WORD(state,status)=BUTTON_DATA_WORD(state,status)&~(u32)BBK_STA_BTN_CHECKED;
            native_gui_InvalidateRect(current,0,0);
        }
        current=GUI_WINDOW_WORD(current,link.control.next);if(!current || (GUI_WINDOW_WORD(current,style)&BBK_WS_GROUP))break;
    }
    return GUI_WINDOW_WORD(control,id);
}
