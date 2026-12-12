/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define T(a) ((volatile native_gui_dialog_template*)(a))
#define D(a) ((volatile native_gui_control_data*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
extern native_addr32 native_gui_GetDlgItem(native_addr32,unsigned);
extern int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
extern unsigned native_gui_IsWindowEnabled(native_addr32);
extern native_addr32 native_gui_CreateWindowEx(native_addr32,native_addr32,unsigned,unsigned,unsigned,int,int,int,int,native_addr32,unsigned);

FN(native_gui_DefaultDialogProc)
int native_gui_DefaultDialogProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    if(message==0x60){
        native_addr32 data=WORD(lp+48);
        for(int i=0;i<T(data)->control_count;++i){
            native_addr32 at=T(data)->controls+(unsigned)i*40;
            native_addr32 child=native_gui_CreateWindowEx(D(at)->class_name,D(at)->caption,D(at)->style|0x40000000,
                D(at)->exstyle,(unsigned)D(at)->id,D(at)->x,D(at)->y,D(at)->width,D(at)->height,window,D(at)->additional_data);
            if(child==~0u){native_gui_DestroyAllControls(window);return child;}
        }
        return 0;
    }
    if(message==0x66){native_gui_EndDialog(window,2);return 0;}
    if(message==0x126){
        native_addr32 child=native_gui_GetDlgDefPushButton(window);
        return child?native_gui_GetDlgCtrlID(child):0;
    }
    if(message==0x127){
        native_addr32 child=native_gui_GetDlgItem(window,wp);
        if((unsigned)native_gui_SendMessage(child,0x122,0,0)&0x200){
            native_addr32 old=native_gui_GetDlgDefPushButton(window);
            if(old){native_gui_ExcludeWindowStyle(old,1);native_gui_InvalidateRect(old,0,1);}
            native_gui_IncludeWindowStyle(child,1);native_gui_InvalidateRect(child,0,1);return old;
        }
    }else if(message==0x10){
        if(wp==1)native_gui_SendMessage(window,0x120,2,0);
        else if(wp==0x1c){
            native_addr32 child=native_gui_GetFocusChild(window);
            if(!child)child=native_gui_GetDlgDefPushButton(window);
            if(child)native_gui_SendMessage(window,0x120,native_gui_GetDlgCtrlID(child),0);
        }else if(wp==0x67 || wp==0x69 || wp==0x6a || wp==0x6c){
            native_addr32 old=native_gui_GetFocusChild(window);
            if(!old || !((unsigned)native_gui_SendMessage(old,0x122,0,0)&1)){
                native_addr32 next=native_gui_GetNextDlgGroupItem(window,old,(wp&0xffff)!=0x6c && (wp&0xffff)!=0x6a);
                if(next==old)return 0;
                if((unsigned)native_gui_SendMessage(old,0x122,0,0)&0x1000)return 0;
                native_gui_SetFocus(next);
                native_gui_SendMessage(window,0x127,native_gui_GetDlgCtrlID(next),0);
                if((unsigned)native_gui_SendMessage(next,0x122,0,0)&0x400){
                    native_gui_SendMessage(next,0xf0f5,0,0);
                    native_gui_ExcludeWindowStyle(old,0x10000);native_gui_IncludeWindowStyle(next,0x10000);
                }
                return 0;
            }
        }
    }else if(message==0x120 && wp==2){
        native_addr32 child=native_gui_GetDlgItem(window,wp);
        if(child && native_gui_IsWindowEnabled(child) && native_gui_IsWindowVisible(child))native_gui_EndDialog(window,wp);
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
