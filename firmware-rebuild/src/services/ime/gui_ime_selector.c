/* SPDX-License-Identifier: Apache-2.0 - actual secondary IME WndProc.
 * The private selector rows are fixed native data, populated by the real
 * ListBox control. Invalid row/index/failed-allocation domains are not native
 * runtime test cases. The original nine-byte clear (not nine words) remains. */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_shell_windows.h"
#include "native_ime_state_ram.h"
#include "native_boot_io.h"
#include "native_ime_modes.h"
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "basic_controls_abi.h"
#include "native_gui_control.h"
#include "native_gui_focus.h"
#include "native_gui_bitblt.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
#include "native_runtime_bytes.h"
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
#include "native_gui_window_lifecycle_api.h"
void native_gui_WindowToScreen(int,int*,int*);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define SW(a) (*(volatile unsigned*)(a))
#define SB(a) (*(volatile unsigned char*)(a))
#define SH(a) (*(volatile unsigned short*)(a))
static unsigned selector_mode_index(unsigned mode)
{return native_ime_mode_index(mode);}
static void selector_handwriting(unsigned mode)
{
    unsigned area=mode==BIM_IME_SHOUXIE?0:1;SW(IME_WINDOW_ADDR(area))=area;
    native_pen_SetWord5fb8((int)area);
    if(mode==BIM_IME_SHOUXIE)native_pen_AppendFourWords((int)SW(IME_KEY(key_areas[6].left)),(int)SW(IME_KEY(key_areas[6].top)),
                                        (int)SW(IME_KEY(key_areas[6].right)),(int)SW(IME_KEY(key_areas[6].bottom)));
    unsigned choice=SB(IME_RECOGNITION_ADDR(choice)),available=SW(IME_RECOGNITION_ADDR(available));
    if(!choice)SB(IME_RECOGNITION_ADDR(mask))=(unsigned char)available;
    else if(choice==1&&(available&2u))SB(IME_RECOGNITION_ADDR(mask))=2;
    else if(choice==2&&(available&4u))SB(IME_RECOGNITION_ADDR(mask))=4;
    native_pen_SetWord5fc0((int)SW(IME_BOOT_ADDR(pen_masks)+SB(IME_RECOGNITION_ADDR(mask))*4u));
    SH(IME_CANDIDATES_ADDR)=0;SB(IME_MODE_ADDR(count))=0;
}
static void selector_close_post(int window)
{native_gui_PostMessage(window,BIM_MSG_KILLFOCUS,0,0);}

FN(native_gui_ime_SelectorProc)
int native_gui_ime_SelectorProc(int window,int message,unsigned wparam,unsigned lparam)
{
    switch(message){
    case BIM_MSG_CREATE:{
        SW(IME_BOOT_ADDR(list))=0;SB(IME_SELECTOR_ADDR(count))=0;SW(IME_SELECTOR_ADDR(screen_x))=0;SW(IME_SELECTOR_ADDR(screen_y))=0;
        struct native_gui_rectangle client;
        native_gui_GetClientRect((unsigned)window,(unsigned*)&client);
        native_runtime_memset(IME_SELECTOR_ADDR(modes),0,BBK_IME_SELECTOR_CLEAR);
        unsigned list=native_gui_CreateWindowEx(IME_KEY(listbox_class),0,BIM_WS_VISIBLE|BIM_WS_THINFRAME|BIM_STY_LB_NOTIFY,0,IME_LIST_ID,
            0,0,client.right-client.left+1,client.bottom-client.top+1,(unsigned)window,0);
        SW(IME_BOOT_ADDR(list))=list;
        if(list==~0u){
            SW(IME_BOOT_ADDR(list))=0;native_gui_SendMessage(window,BIM_MSG_CLOSE,0,0);SW(IME_WINDOW_ADDR(construction))=list;
            break;
        }
        for(unsigned i=0;i<IME_MODE_COUNT;++i){
            unsigned mode=SW(IME_KEY(mode_masks)+i*4u);
            if(SW(IME_MODE_ADDR(filter))&mode){
                unsigned row=SB(IME_SELECTOR_ADDR(count));SB(IME_SELECTOR_ADDR(count))=(unsigned char)(row+1u);
                SW(IME_SELECTOR_ADDR(modes)+row*4u)=mode;
                native_gui_SendMessage((int)SW(IME_BOOT_ADDR(list)),BIM_MSG_LB_ADDSTRING,0,IME_KEY(labels)+i*IME_LABEL_BYTES);
            }
        }
        break;
    }
    case BIM_MSG_PAINT:native_gui_UpdateWindow(SW(IME_BOOT_ADDR(list)),1);break;
    case BIM_MSG_COMMAND:{
        unsigned notification=wparam>>16,id=(unsigned short)wparam;
        native_gui_GetClientRect(BBK_PINNED_WINDOW,(unsigned*)IME_SELECTOR_ADDR(client));
        if(id!=IME_LIST_ID||notification!=BIM_SIG_LB_CLICKED)break;
        int selected=native_gui_SendMessage((int)SW(IME_BOOT_ADDR(list)),BIM_MSG_LB_GETCURSEL,0,0);
        if(selected==-1)break;
        unsigned chosen=SW(IME_SELECTOR_ADDR(modes)+(unsigned)selected*4u);
        if(SW(IME_MODE_ADDR(mode))!=chosen){
            native_runtime_memset(IME_STROKES_ADDR,0,sizeof(native_ime_strokes));
            /* The selected notification also supplies the original seven-byte clear. */
            native_runtime_memset(IME_CODE_ADDR,0,notification);
            native_runtime_memset(IME_CANDIDATES_ADDR,0,sizeof(native_ime_candidates));
            native_gui_ime_ResetCharacterPage();SB(IME_MODE_ADDR(code))=0;SH(IME_MODE_ADDR(selection))=0;
            SB(IME_BOOT_ADDR(length))=0;SB(IME_MODE_ADDR(layout))=0;SB(IME_WINDOW_ADDR(lowercase))=1;
        }
        SW(IME_MODE_ADDR(mode))=chosen;SB(IME_WINDOW_ADDR(lowercase))=1;
        unsigned current=selector_mode_index(chosen);
        unsigned previous=selector_mode_index(SW(IME_SELECTOR_ADDR(modes)+SB(IME_SELECTOR_ADDR(selected))*4u));
        SB(BBK_IO_POINTER_SAMPLING_MODE)=(unsigned char)(chosen==BIM_IME_SHOUXIE||chosen==BIM_IME_QPSHOUXIE);
        if(current!=previous&&(chosen==BIM_IME_SHOUXIE||chosen==BIM_IME_QPSHOUXIE))selector_handwriting(chosen);
        native_gui_WindowToScreen(window,(int*)IME_SELECTOR_ADDR(screen_x),(int*)IME_SELECTOR_ADDR(screen_y));
        SB(IME_PAINT_ADDR(redraw))=1;SB(IME_MODE_ADDR(layout))=0;
        unsigned y=SH(IME_KEY(panel_y)+current*2u);
        if(y!=SH(IME_KEY(panel_y)+previous*2u))
            native_gui_MoveWindow((int)BBK_PINNED_WINDOW,0,(int)y,160,220-(int)y,1);
        native_gui_PostMessage((int)BBK_PINNED_WINDOW,BIM_MSG_IMECHANGE,current+1,SW(IME_MODE_ADDR(mode)));
        selector_close_post(window);break;
    }
    case BIM_MSG_SETFOCUS:
        SB(IME_BOOT_ADDR(selector_visible))=1;SB(IME_WINDOW_ADDR(selector_pending))=1;
        for(unsigned i=0;i<IME_MODE_COUNT;++i){
            if(SW(IME_SELECTOR_ADDR(modes)+i*4u)==SW(IME_MODE_ADDR(mode))){SB(IME_SELECTOR_ADDR(selected))=(unsigned char)i;break;}
        }
        native_gui_SendMessage((int)SW(IME_BOOT_ADDR(list)),BIM_MSG_LB_SETCURSEL,SB(IME_SELECTOR_ADDR(selected)),0);
        native_gui_SetFocus(SW(IME_BOOT_ADDR(list)));break;
    case BIM_MSG_KEYDOWN:if(wparam==BIM_SCANCODE_ESCAPE)selector_close_post(window);break;
    case BIM_MSG_KILLFOCUS:
        SB(IME_BOOT_ADDR(selector_visible))=0;native_gui_ShowWindow((unsigned)window,BIM_SW_HIDE);SB(IME_PAINT_ADDR(redraw))=1;
        native_gui_UpdateWindow(SW(IME_RECOGNITION_ADDR(owner)),1);native_gui_SetFocus(SW(IME_RECOGNITION_ADDR(owner)));
        native_gui_InvalidateRect(BBK_PINNED_WINDOW,0,0);
        native_gui_ShowWindow(BBK_PINNED_WINDOW,BIM_SW_SHOWNORMAL);break;
    case BIM_MSG_CLOSE:
        if(SW(IME_BOOT_ADDR(list))){native_gui_DestroyControl(SW(IME_BOOT_ADDR(list)));SW(IME_BOOT_ADDR(list))=0;}
        native_gui_DestroyMainWindow((unsigned)window);native_gui_ThrowAwayMessages((unsigned)window);
        native_gui_MainWindowCleanup((unsigned)window);SW(IME_BOOT_ADDR(selector))=0;return 0;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
