/* Static procedure's shared background snapshot is deliberately global. */
#include "native_control_notify.h"
#include "basic_controls_abi.h"
static unsigned text_style(unsigned style){unsigned type=style&15;return type<=2 || type==11 || type==12;}
static void static_notify(u32 window,u32 control,unsigned code)
{u32 parent=native_gui_GetParent(window);native_gui_SendNotifyMessage(parent,GUI_NOTIFY_COMMAND,gui_notify_parameter(control,code),window);}
FN(native_gui_static_CaptureBackground)
u32 native_gui_static_CaptureBackground(u32 window)
{
    Rect r;native_gui_GetClientRect(window,(u32*)&r);int width=add32(sub32(r.right,r.left),1),height=add32(sub32(r.bottom,r.top),1);
    u32 buffer=native_runtime_malloc((u32)width*(u32)height*2u);if(!buffer)return 0;
    int x=0,y=0;native_gui_ClientToScreen(window,&x,&y);native_gui_SaveScreenBox(x,y,width,height,buffer);return buffer;
}
FN(native_gui_static_RestoreBackground)
void native_gui_static_RestoreBackground(u32 window,u32 buffer)
{
    Rect r;native_gui_GetClientRect(window,(u32*)&r);int width=add32(sub32(r.right,r.left),1),height=add32(sub32(r.bottom,r.top),1);
    if(buffer){int x=0,y=0;native_gui_ClientToScreen(window,&x,&y);native_gui_PutSavedBoxOnScreen(x,y,width,height,(void*)buffer);}
}
static void static_paint(u32 window,u32 control)
{
    u32 dc=(u32)native_gui_BeginPaint(window);Rect r;native_gui_GetClientRect(window,(u32*)&r);
    u32 style=native_gui_GetWindowStyle(window);native_gui_static_transparent=(u8)(style&0x20);unsigned type=style&15;
    switch(type){
    case 5:
        if(!native_gui_static_transparent){native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(8));native_gui_FillBox((int)(dc),0,0,add32(sub32(r.right,r.left),1),add32(sub32(r.bottom,r.top),1));}
        break;
    case 8:
        native_gui_Draw3DDownFrame(dc,0,0,r.right,r.bottom,(int)native_gui_GetSysPixelIndex(7));break;
    case 14:{u32 bitmap=GUI_WINDOW_WORD(control,control_state);if(bitmap)native_gui_FillBoxWithBitmap((int)dc,0,0,0,0,(T_GUI_Bitmap*)GUI_WINDOW_WORD(control,control_state));break;}
    case 3:{u32 icon=GUI_WINDOW_WORD(control,control_state);if(icon)native_gui_DrawIcon(dc,0,0,0,0,icon);break;}
    case 11:{
        if(!native_gui_static_transparent){native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));native_gui_FillBox((int)(dc),0,0,r.right,r.bottom);}
        else native_gui_SetBkMode(dc,1);
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex((style&0x04000000u)?7:16));
        native_gui_SetBkColor(dc,native_gui_static_transparent?native_gui_GetWindowBkColor(window):native_gui_GetSysPixelIndex(15));
        u32 caption=native_gui_GetWindowCaption(window);native_gui_SelectFont((int)(dc),(struct T_GUI_LogFont*)(GUI_WINDOW_WORD(control,control_state)));
        if(caption)native_gui_TextOutLen((int)(dc),0,0,(const signed char*)(caption),-1);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,0);break;
    }
    case 0:case 1:case 2:case 12:{
        unsigned flags=type==0?0x10:type==1?0x11:type==2?0x12:0x60;
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex((style&0x04000000u)?7:16));
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,1);else native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(window));
        u32 caption=native_gui_GetWindowCaption(window);if(style&0x80)flags|=0x800;
        native_gui_SelectFont((int)(dc),(struct T_GUI_LogFont*)(GUI_WINDOW_WORD(control,control_state)));if(caption)basic_DrawTextEx(dc,caption,-1,(u32)&r,0,flags);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,0);break;
    }
    case 10:{
        int y=add32(r.top,native_gui_GetSysCharHeight()>>1);native_gui_Draw3DBorder(dc,r.left,y,r.right,r.bottom);
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex((style&0x04000000u)?7:16));
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,1);
        else native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(native_gui_GetParent(window)));
        u32 caption=native_gui_GetWindowCaption(window);if(caption)native_gui_TextOutLen((int)(dc),native_gui_GetSysCharWidth(),2,(const signed char*)(caption),-1);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,0);break;
    }
    }
    native_gui_EndPaint(window,(void*)dc);
}
FN(native_gui_static_proc)
int native_gui_static_proc(int sdk_window,int sdk_message,u32 wp,u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    u32 window=(u32)sdk_window; u32 message=(u32)sdk_message;

    u32 control=native_gui_internal_ControlByKind(window);
    switch(message){
    case 0x60:{
        native_gui_static_capture_first=1;native_gui_static_saved_background=0;
        if(text_style(native_gui_GetWindowStyle(window))){
            u32 font=native_runtime_malloc(72);GUI_WINDOW_WORD(control,control_state)=font;if(!font)return (u32)-2;
            native_runtime_memcpy(font,(unsigned)native_gui_GetSystemFont(),72);
        }else GUI_WINDOW_WORD(control,control_state)=GUI_WINDOW_WORD(control,additional_data);
        return 0;
    }
    case 0x64:
        if(text_style(native_gui_GetWindowStyle(window)))native_runtime_free(GUI_WINDOW_WORD(control,control_state));break;
    case 0x66:
        if(native_gui_static_saved_background)native_runtime_free(native_gui_static_saved_background);break;
    case 0xf173:return GUI_WINDOW_WORD(control,control_state);
    case 0xf172:{
        u32 old=GUI_WINDOW_WORD(control,control_state);GUI_WINDOW_WORD(control,control_state)=wp;unsigned erase=(native_gui_GetWindowStyle(window)&15)==3;
        native_gui_InvalidateRect(window,0,erase);return old;
    }
    case 0x122:return 0x1000;
    case 0x21:
        if((native_gui_GetWindowStyle(window)&15)==10)return 3;
        return (native_gui_GetWindowStyle(window)&0x100)?12:1;
    case 0xb2:
        if(native_gui_GetWindowStyle(window)&0x20)return 0;break;
    case 0xb0:
        if(native_gui_GetWindowStyle(window)&0x20){
            if(native_gui_static_capture_first){native_gui_static_saved_background=native_gui_static_CaptureBackground(window);return 0;}
            if(native_gui_static_saved_background)native_gui_static_RestoreBackground(window,native_gui_static_saved_background);
            native_gui_static_capture_first=1;return 0;
        }break;
    case 0x30:case 0x31:{
        u32 style=native_gui_GetWindowStyle(window);if(!text_style(style))break;
        if(!(style&0x04000000u)){
            if(message==0x30)native_gui_static_saved_color=native_gui_SetWindowBkColor(window,native_gui_GetSysPixelIndex(9));
            else native_gui_SetWindowBkColor(window,native_gui_static_saved_color);
            native_gui_InvalidateRect(window,0,1);
        }
        if(native_gui_GetWindowStyle(window)&0x100)static_notify(window,control,message==0x30?5:6);break;
    }
    case 0xb1:static_paint(window,control);break;
    case 3:if(native_gui_GetWindowStyle(window)&0x100)static_notify(window,control,1);break;
    case 1:if(native_gui_GetWindowStyle(window)&0x100)static_notify(window,control,4);break;
    case 0x10:if((native_gui_GetWindowStyle(window)&0x100)&&wp==28)static_notify(window,control,4);break;
    case 0x131:if(lp)native_runtime_memcpy(GUI_WINDOW_WORD(control,control_state),lp,72);break;
    case 0x134:native_gui_static_capture_first=0;native_gui_SetWindowCaption(window,lp);native_gui_InvalidateRect(window,0,1);break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
