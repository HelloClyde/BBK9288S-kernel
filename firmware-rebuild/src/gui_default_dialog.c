/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_button_progress_protocol.h"
#include "native_gui_window_style.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define T(a) ((volatile native_gui_dialog_template*)(a))
#define D(a) ((volatile native_gui_control_data*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
#include "native_gui_window_lifecycle_api.h"
extern native_addr32 native_gui_CreateWindowEx(native_addr32,native_addr32,unsigned,unsigned,unsigned,int,int,int,int,native_addr32,unsigned);

FN(native_gui_DefaultDialogProc)
int native_gui_DefaultDialogProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    if(message==BBK_MSG_CREATE){
        native_addr32 data=WORD(lp+48);
        for(int i=0;i<T(data)->control_count;++i){
            native_addr32 at=T(data)->controls+(unsigned)i*40;
            native_addr32 child=native_gui_CreateWindowEx(D(at)->class_name,D(at)->caption,D(at)->style|BBK_WS_CHILD,
                D(at)->exstyle,(unsigned)D(at)->id,D(at)->x,D(at)->y,D(at)->width,D(at)->height,window,D(at)->additional_data);
            if(child==~0u){native_gui_DestroyAllControls(window);return child;}
        }
        return 0;
    }
    if(message==BBK_MSG_CLOSE){native_gui_EndDialog(window,2);return 0;}
    if(message==BBK_MSG_DLG_GETDEFID){
        native_addr32 child=native_gui_GetDlgDefPushButton(window);
        return child?native_gui_GetDlgCtrlID(child):0;
    }
    if(message==BBK_MSG_DLG_SETDEFID){
        native_addr32 child=native_gui_GetDlgItem(window,wp);
        if((unsigned)native_gui_SendMessage(child,BBK_MSG_GETDLGCODE,0,0)&BBK_DLGCODE_PUSHBUTTON){
            native_addr32 old=native_gui_GetDlgDefPushButton(window);
            if(old){native_gui_ExcludeWindowStyle(old,1);native_gui_InvalidateRect(old,0,1);}
            native_gui_IncludeWindowStyle(child,1);native_gui_InvalidateRect(child,0,1);return old;
        }
    }else if(message==BBK_MSG_KEYDOWN){
        if(wp==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_COMMAND,2,0);
        else if(wp==BBK_SCANCODE_ENTER){
            native_addr32 child=native_gui_GetFocusChild(window);
            if(!child)child=native_gui_GetDlgDefPushButton(window);
            if(child)native_gui_SendMessage(window,BBK_MSG_COMMAND,native_gui_GetDlgCtrlID(child),0);
        }else if(wp==BBK_SCANCODE_CURSORBLOCKUP || wp==BBK_SCANCODE_CURSORBLOCKLEFT || wp==BBK_SCANCODE_CURSORBLOCKRIGHT || wp==BBK_SCANCODE_CURSORBLOCKDOWN){
            native_addr32 old=native_gui_GetFocusChild(window);
            if(!old || !((unsigned)native_gui_SendMessage(old,BBK_MSG_GETDLGCODE,0,0)&BBK_DLGCODE_WANTARROWS)){
                native_addr32 next=native_gui_GetNextDlgGroupItem(window,old,(wp&0xffff)!=BBK_SCANCODE_CURSORBLOCKDOWN && (wp&0xffff)!=BBK_SCANCODE_CURSORBLOCKRIGHT);
                if(next==old)return 0;
                if((unsigned)native_gui_SendMessage(old,BBK_MSG_GETDLGCODE,0,0)&BBK_DLGCODE_STATIC)return 0;
                native_gui_SetFocus(next);
                native_gui_SendMessage(window,BBK_MSG_DLG_SETDEFID,native_gui_GetDlgCtrlID(next),0);
                if((unsigned)native_gui_SendMessage(next,BBK_MSG_GETDLGCODE,0,0)&BBK_DLGCODE_RADIOBUTTON){
                    native_gui_SendMessage(next,BBK_MSG_BTN_CLICK,0,0);
                    native_gui_ExcludeWindowStyle(old,BBK_WS_TABSTOP);native_gui_IncludeWindowStyle(next,BBK_WS_TABSTOP);
                }
                return 0;
            }
        }
    }else if(message==BBK_MSG_COMMAND && wp==2){
        native_addr32 child=native_gui_GetDlgItem(window,wp);
        if(child && native_gui_IsWindowEnabled(child) && native_gui_IsWindowVisible(child))native_gui_EndDialog(window,wp);
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
