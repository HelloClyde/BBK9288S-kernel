/* SPDX-License-Identifier: Apache-2.0
 * Static control. The background snapshot, capture flag and focus color
 * are shared by all instances, as on the original system. */
#include "native_control_notify.h"
#include "native_static_control_protocol.h"
#include "native_gui_font_cell.h"
#include "basic_controls_abi.h"

/* Only these styles allocate, copy and release a private logical font.
 * Group boxes draw a caption without allocating this record. */
static unsigned text_style(unsigned style)
{
    unsigned type=style&BBK_STY_STATIC_TYPEMASK;
    return type<=BBK_STY_STATIC_RIGHT || type==BBK_STY_STATIC_SIMPLE ||
           type==BBK_STY_STATIC_LEFTNOWORDWRAP;
}

static void static_notify(u32 window,u32 control,enum NativeStaticNotification code)
{
    u32 parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage(parent,GUI_NOTIFY_COMMAND,gui_notify_parameter(control,code),window);
}

FN(native_gui_static_CaptureBackground)
u32 native_gui_static_CaptureBackground(u32 window)
{
    Rect r;
    native_gui_GetClientRect(window,(u32*)&r);
    int width=add32(sub32(r.right,r.left),1);
    int height=add32(sub32(r.bottom,r.top),1);
    u32 buffer=native_runtime_malloc((u32)width*(u32)height*2u);
    if(!buffer)return 0;
    int x=0,y=0;
    native_gui_ClientToScreen(window,&x,&y);
    native_gui_SaveScreenBox(x,y,width,height,buffer);
    return buffer;
}

FN(native_gui_static_RestoreBackground)
void native_gui_static_RestoreBackground(u32 window,u32 buffer)
{
    Rect r;
    native_gui_GetClientRect(window,(u32*)&r);
    int width=add32(sub32(r.right,r.left),1);
    int height=add32(sub32(r.bottom,r.top),1);
    if(buffer){
        int x=0,y=0;
        native_gui_ClientToScreen(window,&x,&y);
        native_gui_PutSavedBoxOnScreen(x,y,width,height,(void*)buffer);
    }
}

static void static_paint(u32 window,u32 control)
{
    u32 dc=(u32)native_gui_BeginPaint(window);
    Rect r;
    native_gui_GetClientRect(window,(u32*)&r);
    u32 style=native_gui_GetWindowStyle(window);
    native_gui_static_transparent=(u8)(style&BBK_STY_STATIC_BKTRANSPARENT);
    unsigned type=style&BBK_STY_STATIC_TYPEMASK;
    switch(type){
    case BBK_STY_STATIC_GRAYRECT:
        if(!native_gui_static_transparent){
            native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(BBK_PIXEL_LIGHTGRAY));
            native_gui_FillBox((int)dc,0,0,add32(sub32(r.right,r.left),1),add32(sub32(r.bottom,r.top),1));
        }
        break;
    case BBK_STY_STATIC_GRAYFRAME:
        native_gui_Draw3DDownFrame(dc,0,0,r.right,r.bottom,(int)native_gui_GetSysPixelIndex(BBK_PIXEL_DARKGRAY));
        break;
    case BBK_STY_STATIC_BITMAP:{
        /* The second volatile fetch supplies the actual bitmap. */
        u32 bitmap=GUI_WINDOW_WORD(control,control_state);
        if(bitmap)native_gui_FillBoxWithBitmap((int)dc,0,0,0,0,
                                               (T_GUI_Bitmap*)GUI_WINDOW_WORD(control,control_state));
        break;
    }
    case BBK_STY_STATIC_ICON:{
        u32 icon=GUI_WINDOW_WORD(control,control_state);
        if(icon)native_gui_DrawIcon(dc,0,0,0,0,icon);
        break;
    }
    case BBK_STY_STATIC_SIMPLE:{
        if(!native_gui_static_transparent){
            native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(BBK_PIXEL_LIGHTWHITE));
            native_gui_FillBox((int)dc,0,0,r.right,r.bottom);
        }else native_gui_SetBkMode(dc,BBK_BM_TRANSPARENT);
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(
            (style&BBK_WS_DISABLED)?BBK_PIXEL_DARKGRAY:BBK_PIXEL_BLACK));
        native_gui_SetBkColor(dc,native_gui_static_transparent
            ?native_gui_GetWindowBkColor(window):native_gui_GetSysPixelIndex(BBK_PIXEL_LIGHTWHITE));
        u32 caption=native_gui_GetWindowCaption(window);
        native_gui_SelectFont((int)dc,(T_GUI_LogFont*)GUI_WINDOW_WORD(control,control_state));
        if(caption)native_gui_TextOutLen((int)dc,0,0,(const signed char*)caption,-1);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,BBK_BM_OPAQUE);
        break;
    }
    case BBK_STY_STATIC_LEFT:
    case BBK_STY_STATIC_CENTER:
    case BBK_STY_STATIC_RIGHT:
    case BBK_STY_STATIC_LEFTNOWORDWRAP:{
        unsigned flags=type==BBK_STY_STATIC_LEFT?BBK_DT_WORDBREAK:
                       type==BBK_STY_STATIC_CENTER?(BBK_DT_WORDBREAK|BBK_DT_CENTER):
                       type==BBK_STY_STATIC_RIGHT?(BBK_DT_WORDBREAK|BBK_DT_RIGHT):
                       (BBK_DT_SINGLELINE|BBK_DT_EXPANDTABS);
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(
            (style&BBK_WS_DISABLED)?BBK_PIXEL_DARKGRAY:BBK_PIXEL_BLACK));
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,BBK_BM_TRANSPARENT);
        else native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(window));
        u32 caption=native_gui_GetWindowCaption(window);
        if(style&BBK_STY_STATIC_NOPREFIX)flags|=BBK_DT_NOPREFIX;
        native_gui_SelectFont((int)dc,(T_GUI_LogFont*)GUI_WINDOW_WORD(control,control_state));
        if(caption)basic_DrawTextEx(dc,caption,-1,(u32)&r,0,flags);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,BBK_BM_OPAQUE);
        break;
    }
    case BBK_STY_STATIC_GROUPBOX:{
        int y=add32(r.top,native_gui_GetSysCharHeight()>>1);
        native_gui_Draw3DBorder(dc,r.left,y,r.right,r.bottom);
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(
            (style&BBK_WS_DISABLED)?BBK_PIXEL_DARKGRAY:BBK_PIXEL_BLACK));
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,BBK_BM_TRANSPARENT);
        else native_gui_SetBkColor(dc,native_gui_GetWindowBkColor(native_gui_GetParent(window)));
        u32 caption=native_gui_GetWindowCaption(window);
        if(caption)native_gui_TextOutLen((int)dc,native_gui_GetSysCharWidth(),2,(const signed char*)caption,-1);
        if(native_gui_static_transparent)native_gui_SetBkMode(dc,BBK_BM_OPAQUE);
        break;
    }
    }
    native_gui_EndPaint(window,(void*)dc);
}

FN(native_gui_static_proc)
int native_gui_static_proc(int sdk_window,int sdk_message,u32 wp,u32 lp)
{
    u32 window=(u32)sdk_window;
    u32 message=(u32)sdk_message;
    u32 control=native_gui_internal_ControlByKind(window);
    switch(message){
    case BBK_MSG_CREATE:{
        native_gui_static_capture_first=1;
        native_gui_static_saved_background=0;
        if(text_style(native_gui_GetWindowStyle(window))){
            u32 font=native_runtime_malloc(sizeof(T_GUI_LogFont));
            GUI_WINDOW_WORD(control,control_state)=font;
            if(!font)return (u32)-2;
            native_runtime_memcpy(font,(unsigned)native_gui_GetSystemFont(),sizeof(T_GUI_LogFont));
        }else GUI_WINDOW_WORD(control,control_state)=GUI_WINDOW_WORD(control,additional_data);
        return 0;
    }
    case BBK_MSG_DESTROY:
        if(text_style(native_gui_GetWindowStyle(window)))
            native_runtime_free(GUI_WINDOW_WORD(control,control_state));
        break;
    case BBK_MSG_CLOSE:
        if(native_gui_static_saved_background)native_runtime_free(native_gui_static_saved_background);
        break;
    /* GETIMAGE and SETIMAGE operate on the same raw slot as the text
     * font. The stock procedure does not filter these requests by style. */
    case BBK_MSG_STATIC_GETIMAGE:
        return GUI_WINDOW_WORD(control,control_state);
    case BBK_MSG_STATIC_SETIMAGE:{
        u32 old=GUI_WINDOW_WORD(control,control_state);
        GUI_WINDOW_WORD(control,control_state)=wp;
        unsigned erase=(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_TYPEMASK)==BBK_STY_STATIC_ICON;
        native_gui_InvalidateRect(window,0,erase);
        return old;
    }
    case BBK_MSG_GETDLGCODE:
        return BBK_DLGCODE_STATIC;
    case BBK_MSG_NCHITTEST:
        if((native_gui_GetWindowStyle(window)&BBK_STY_STATIC_TYPEMASK)==BBK_STY_STATIC_GROUPBOX)
            return BBK_HT_TRANSPARENT;
        return (native_gui_GetWindowStyle(window)&BBK_STY_STATIC_NOTIFY)?BBK_HT_CLIENT:BBK_HT_OUT;
    case BBK_MSG_NCPAINT:
        if(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_BKTRANSPARENT)return 0;
        break;
    case BBK_MSG_ERASEBKGND:
        if(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_BKTRANSPARENT){
            if(native_gui_static_capture_first){
                native_gui_static_saved_background=native_gui_static_CaptureBackground(window);
                return 0;
            }
            if(native_gui_static_saved_background)
                native_gui_static_RestoreBackground(window,native_gui_static_saved_background);
            native_gui_static_capture_first=1;
            return 0;
        }
        break;
    case BBK_MSG_SETFOCUS:
    case BBK_MSG_KILLFOCUS:{
        u32 style=native_gui_GetWindowStyle(window);
        if(!text_style(style))break;
        if(!(style&BBK_WS_DISABLED)){
            if(message==BBK_MSG_SETFOCUS)
                native_gui_static_saved_color=native_gui_SetWindowBkColor(window,native_gui_GetSysPixelIndex(BBK_PIXEL_BLUE));
            else native_gui_SetWindowBkColor(window,native_gui_static_saved_color);
            native_gui_InvalidateRect(window,0,1);
        }
        if(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_NOTIFY)
            static_notify(window,control,message==BBK_MSG_SETFOCUS?BBK_SIG_STATIC_SETFOCUS:BBK_SIG_STATIC_KILLFOCUS);
        break;
    }
    case BBK_MSG_PAINT:
        static_paint(window,control);
        break;
    case BBK_MSG_LBUTTONDBLCLK:
        if(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_NOTIFY)
            static_notify(window,control,BBK_SIG_STATIC_DBLCLK);
        break;
    case BBK_MSG_LBUTTONDOWN:
        if(native_gui_GetWindowStyle(window)&BBK_STY_STATIC_NOTIFY)
            static_notify(window,control,BBK_SIG_STATIC_CLICKED);
        break;
    case BBK_MSG_KEYDOWN:
        if((native_gui_GetWindowStyle(window)&BBK_STY_STATIC_NOTIFY)&&wp==BBK_SCANCODE_ENTER)
            static_notify(window,control,BBK_SIG_STATIC_CLICKED);
        break;
    case BBK_MSG_SETFONT:
        if(lp)native_runtime_memcpy(GUI_WINDOW_WORD(control,control_state),lp,sizeof(T_GUI_LogFont));
        break;
    case BBK_MSG_SETTEXT:
        native_gui_static_capture_first=0;
        native_gui_SetWindowCaption(window,lp);
        native_gui_InvalidateRect(window,0,1);
        break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
