/* Desktop mouse routing preserves native hover/drag state and event order. */
#include "desktop_abi.h"
#include "native_desktop_messages.h"
#include "native_window_fields.h"
static u32 packed(int x,int y){return ((u32)x&65535u)|((u32)y<<16);}
FN(native_gui_desk_Mouse)
u32 native_gui_desk_Mouse(unsigned message,u32 parameter,int x,int y)
{
    if(message==DESK_MSG_WINDOWCHANGED){native_gui_desk_input_context.pressed_window=0xffffffffu;native_gui_desk_input_context.hover_window=0;native_gui_desk_input_context.hit_code=0;return 0;}
    u32 coords=packed(x,y);
    if(!native_gui_desk_InputFilter(0,message,parameter,coords))return 0;
    u32 capture=native_gui_desk_capture;
    if(capture){native_gui_PostMessage(capture,message,parameter|DESK_KS_CAPTURED,coords);return 0;}
    u32 current=native_gui_desk_input_context.pressed_window,old_hit=0;
    if(current!=0xffffffffu&&current)old_hit=(unsigned)native_gui_SendMessage(current,DESK_MSG_NCHITTEST,(u32)x,(u32)y);
    u32 child=native_gui_desk_WindowAt(x,y),window=child,hit=0;int local_x=0,local_y=0;
    if(child&&RAW16(GUI_WINDOW_ADDR(child,kind))==DESKTOP_CONTROL_KIND){window=GUI_WINDOW_WORD(child,owner);hit=DESK_HT_CLIENT;native_gui_desk_input_context.hit_code=DESK_HT_CLIENT;}
    else{child=0;if(window)hit=(unsigned)native_gui_SendMessage(window,DESK_MSG_NCHITTEST,(u32)x,(u32)y);}
    if(window){local_x=sub32(x,(int)GUI_WINDOW_WORD(window,client.left));local_y=sub32(y,(int)GUI_WINDOW_WORD(window,client.top));}
    switch(message){
    case DESK_MSG_MOUSEMOVE:
        current=native_gui_desk_input_context.pressed_window;
        if(current!=0xffffffffu){
            if(current)native_gui_PostMessage(current,DESK_MSG_NCMOUSEMOVE,old_hit,coords);
            else native_gui_PostMessage(0,DESK_MSG_DT_MOUSEMOVE,window?0:1,coords);
            return 0;
        }
        if(!window){
            u32 previous=native_gui_desk_input_context.hover_window;
            if(previous){native_gui_PostMessage(previous,DESK_MSG_MOUSEMOVEIN,0,0);native_gui_PostMessage(native_gui_desk_input_context.hover_window,DESK_MSG_NCMOUSEMOVE,1,coords);}
            native_gui_desk_input_context.hover_window=0;return 0;
        }
        if(native_gui_desk_input_context.hover_window!=window){
            u32 previous=native_gui_desk_input_context.hover_window;
            if(previous){native_gui_PostMessage(previous,DESK_MSG_MOUSEMOVEIN,0,window);native_gui_PostMessage(native_gui_desk_input_context.hover_window,DESK_MSG_NCMOUSEMOVE,1,coords);}
            native_gui_PostMessage(window,DESK_MSG_MOUSEMOVEIN,1,native_gui_desk_input_context.hover_window);
            native_gui_desk_input_context.hover_window=window;native_gui_desk_input_context.hit_code=hit;
        }
        if(native_gui_desk_input_context.hit_code!=hit){
            native_gui_PostMessage(native_gui_desk_input_context.hover_window,DESK_MSG_MOUSEMOVEIN,hit==DESK_HT_CLIENT?1:0,window);
            native_gui_desk_input_context.hit_code=hit;
        }
        if(GUI_WINDOW_WORD(window,style)&DESK_WS_DISABLED)return 0;
        if(hit==DESK_HT_CLIENT){native_gui_PostMessage(window,DESK_MSG_NCMOUSEMOVE,hit,coords);native_gui_PostMessage(window,DESK_MSG_MOUSEMOVE,parameter,packed(local_x,local_y));}
        else native_gui_PostMessage(window,DESK_MSG_NCMOUSEMOVE,hit,coords);
        return 0;
    case DESK_MSG_LBUTTONDOWN:case DESK_MSG_RBUTTONDOWN:
        native_gui_desk_input_context.hit_code=hit;
        if(window){
            if(native_gui_desk_menu)native_gui_desk_CloseMenu();
            if(GUI_WINDOW_WORD(window,style)&DESK_WS_DISABLED)return 0;
            if(!child){
                if(!native_gui_desk_IsFront(window))native_gui_desk_Raise(window,1,coords);
                if(native_gui_desk_Activate(window)!=window)native_gui_PostMessage(window,DESK_MSG_MOUSEACTIVE,hit,0);
            }
            if(hit==DESK_HT_CLIENT){native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));native_gui_desk_input_context.pressed_window=0xffffffffu;}
            else{native_gui_desk_input_context.pressed_window=(hit&DESK_HT_NEEDCAPTURE)?window:0xffffffffu;native_gui_PostMessage(window,message+DESK_MSG_NCMOUSEOFF,hit,coords);}
        }else{
            native_gui_desk_Activate(0);native_gui_desk_input_context.pressed_window=0;native_gui_PostMessage(0,message+DESK_MSG_DT_MOUSEOFF,parameter,coords);
        }
        return 0;
    case DESK_MSG_LBUTTONUP:case DESK_MSG_RBUTTONUP:
        current=native_gui_desk_input_context.pressed_window;
        if(current!=0xffffffffu){
            if(current)native_gui_PostMessage(current,message+DESK_MSG_NCMOUSEOFF,old_hit,coords);
            else if(!window)native_gui_PostMessage(0,message+DESK_MSG_DT_MOUSEOFF,parameter,coords);
            native_gui_desk_input_context.pressed_window=0xffffffffu;return 0;
        }
        if(window){
            if(GUI_WINDOW_WORD(window,style)&DESK_WS_DISABLED)return 0;
            if(hit==DESK_HT_CLIENT)native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));
            else native_gui_PostMessage(window,message+DESK_MSG_NCMOUSEOFF,hit,coords);
        }else native_gui_PostMessage(0,message+DESK_MSG_DT_MOUSEOFF,parameter,coords);
        return 0;
    case DESK_MSG_LBUTTONDBLCLK:case DESK_MSG_RBUTTONDBLCLK:
        if(window){
            if(GUI_WINDOW_WORD(window,style)&DESK_WS_DISABLED)return 0;
            if(hit==DESK_HT_CLIENT)native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));
            else native_gui_PostMessage(window,message+DESK_MSG_NCMOUSEOFF,hit,coords);
        }else native_gui_PostMessage(0,message+DESK_MSG_DT_MOUSEOFF,parameter,coords);
        return 0;
    default:return 0;
    }
}

__attribute__((used,aligned(4),section(".bss.native_gui_desk_input_context")))
__typeof__(native_gui_desk_input_context) native_gui_desk_input_context;
_Static_assert(sizeof(native_gui_desk_input_context)==12,"native_gui_desk_input_context RAM extent");
