/* Desktop mouse routing preserves native hover/drag state and event order. */
#include "desktop_abi.h"
static u32 packed(int x,int y){return ((u32)x&65535u)|((u32)y<<16);}
FN(native_gui_desk_Mouse)
u32 native_gui_desk_Mouse(unsigned message,u32 parameter,int x,int y)
{
    if(message==0x165){native_gui_desk_input_context[1]=0xffffffffu;native_gui_desk_input_context[0]=0;native_gui_desk_input_context[2]=0;return 0;}
    u32 coords=packed(x,y);
    if(!native_gui_desk_InputFilter(0,message,parameter,coords))return 0;
    u32 capture=native_gui_desk_capture;
    if(capture){native_gui_PostMessage(capture,message,parameter|0x400,coords);return 0;}
    u32 current=native_gui_desk_input_context[1],old_hit=0;
    if(current!=0xffffffffu&&current)old_hit=(unsigned)native_gui_SendMessage(current,0x21,(u32)x,(u32)y);
    u32 child=native_gui_desk_WindowAt(x,y),window=child,hit=0;int local_x=0,local_y=0;
    if(child&&RAW16(child+2)==0x12){window=W32(child,184);hit=12;native_gui_desk_input_context[2]=12;}
    else{child=0;if(window)hit=(unsigned)native_gui_SendMessage(window,0x21,(u32)x,(u32)y);}
    if(window){local_x=sub32(x,(int)W32(window,20));local_y=sub32(y,(int)W32(window,24));}
    switch(message){
    case 4:
        current=native_gui_desk_input_context[1];
        if(current!=0xffffffffu){
            if(current)native_gui_PostMessage(current,11,old_hit,coords);
            else native_gui_PostMessage(0,0xe5,window?0:1,coords);
            return 0;
        }
        if(!window){
            u32 previous=native_gui_desk_input_context[0];
            if(previous){native_gui_PostMessage(previous,0x50,0,0);native_gui_PostMessage(native_gui_desk_input_context[0],11,1,coords);}
            native_gui_desk_input_context[0]=0;return 0;
        }
        if(native_gui_desk_input_context[0]!=window){
            u32 previous=native_gui_desk_input_context[0];
            if(previous){native_gui_PostMessage(previous,0x50,0,window);native_gui_PostMessage(native_gui_desk_input_context[0],11,1,coords);}
            native_gui_PostMessage(window,0x50,1,native_gui_desk_input_context[0]);
            native_gui_desk_input_context[0]=window;native_gui_desk_input_context[2]=hit;
        }
        if(native_gui_desk_input_context[2]!=hit){
            native_gui_PostMessage(native_gui_desk_input_context[0],0x50,hit==12?1:0,window);
            native_gui_desk_input_context[2]=hit;
        }
        if(W32(window,36)&0x04000000u)return 0;
        if(hit==12){native_gui_PostMessage(window,11,hit,coords);native_gui_PostMessage(window,4,parameter,packed(local_x,local_y));}
        else native_gui_PostMessage(window,11,hit,coords);
        return 0;
    case 1:case 5:
        native_gui_desk_input_context[2]=hit;
        if(window){
            if(native_gui_desk_menu)native_gui_desk_CloseMenu();
            if(W32(window,36)&0x04000000u)return 0;
            if(!child){
                if(!native_gui_desk_IsFront(window))native_gui_desk_Raise(window,1,coords);
                if(native_gui_desk_Activate(window)!=window)native_gui_PostMessage(window,0x32,hit,0);
            }
            if(hit==12){native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));native_gui_desk_input_context[1]=0xffffffffu;}
            else{native_gui_desk_input_context[1]=(hit&0x10)?window:0xffffffffu;native_gui_PostMessage(window,message+7,hit,coords);}
        }else{
            native_gui_desk_Activate(0);native_gui_desk_input_context[1]=0;native_gui_PostMessage(0,message+0xe1,parameter,coords);
        }
        return 0;
    case 2:case 6:
        current=native_gui_desk_input_context[1];
        if(current!=0xffffffffu){
            if(current)native_gui_PostMessage(current,message+7,old_hit,coords);
            else if(!window)native_gui_PostMessage(0,message+0xe1,parameter,coords);
            native_gui_desk_input_context[1]=0xffffffffu;return 0;
        }
        if(window){
            if(W32(window,36)&0x04000000u)return 0;
            if(hit==12)native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));
            else native_gui_PostMessage(window,message+7,hit,coords);
        }else native_gui_PostMessage(0,message+0xe1,parameter,coords);
        return 0;
    case 3:case 7:
        if(window){
            if(W32(window,36)&0x04000000u)return 0;
            if(hit==12)native_gui_PostMessage(window,message,parameter,packed(local_x,local_y));
            else native_gui_PostMessage(window,message+7,hit,coords);
        }else native_gui_PostMessage(0,message+0xe1,parameter,coords);
        return 0;
    default:return 0;
    }
}
