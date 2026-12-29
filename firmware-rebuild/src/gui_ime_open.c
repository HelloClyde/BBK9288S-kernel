/* SPDX-License-Identifier: Apache-2.0 - IME SDK/opening and mode transitions.
 * Unvalidated recovery WIP. Normal mode values are the nine entries in the
 * original read-only table. An invalid mode left saved registers undefined in
 * the factory index search; index zero is a deliberate deterministic fallback
 * for that unsupported domain, which is not exercised against factory code. */
#include "native_gui_message_calls.h"
#include "native_gui_text_calls.h"
#include "native_gui_window_calls.h"
#include "native_shell_windows.h"
#include "native_retained_ram.h"
#include "native_ime_state_ram.h"
#include "native_boot_io.h"
#include "native_ime_modes.h"
#include "paint_abi.h"
#include "native_gui_ime.h"
#include "native_gui_lifecycle.h"
#include "native_recovered_calls.h"
#include "native_gui_bitblt.h"
#include "native_subsystems.h"
unsigned char native_settings_GetHandwrite(void);
#include "native_runtime_bytes.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define IW(a) (*(volatile unsigned*)(a))
#define IB(a) (*(volatile unsigned char*)(a))
#define IH(a) (*(volatile unsigned short*)(a))

static unsigned mode_index(unsigned mode)
{return native_ime_mode_index(mode);}
static void select_mode(unsigned requested)
{
    IB(IME_RECOGNITION_ADDR(choice))=requested==BIM_IME_SHUZI?2:requested==BIM_IME_ENGLISH?1:0;
    unsigned remembered=BBK_RETAINED.ime.mode;
    IW(IME_MODE_ADDR(mode))=((requested&IME_CHINESE_CODES)&&(remembered&IME_CHINESE_CODES)&&
                   (remembered&IW(IME_MODE_ADDR(filter))))?remembered:requested;
}
static void set_handwriting_kind(unsigned mode)
{
    unsigned choice=IB(IME_RECOGNITION_ADDR(choice)),available=IW(IME_RECOGNITION_ADDR(available));
    if(choice==0)IB(IME_RECOGNITION_ADDR(mask))=(unsigned char)available;
    else if(choice==1&&(available&(mode==BIM_IME_SHOUXIE?2u:10u)))IB(IME_RECOGNITION_ADDR(mask))=2;
    else if(choice==2&&(available&4u))IB(IME_RECOGNITION_ADDR(mask))=4;
    native_pen_SetWord5fc0((int)IW(IME_BOOT_ADDR(pen_masks)+IB(IME_RECOGNITION_ADDR(mask))*4u));
    IH(IME_CANDIDATES_ADDR)=0;IB(IME_MODE_ADDR(count))=0;
}

FN(native_gui_SetCurIme)
void native_gui_SetCurIme(int requested)
{
    if(!IW(IME_BOOT_ADDR(window))){IW(IME_MODE_ADDR(mode))=(unsigned)requested;return;}
    unsigned previous=mode_index(IW(IME_MODE_ADDR(mode)));
    select_mode((unsigned)requested);
    unsigned current=mode_index(IW(IME_MODE_ADDR(mode)));
    if(current!=previous){
        native_runtime_memset(IME_STROKES_ADDR,0,sizeof(native_ime_strokes));
        native_runtime_memset(IME_CODE_ADDR,0,sizeof(native_ime_code));
        native_gui_ime_CopyCharacters(0,10,IME_CANDIDATES_ADDR);
        IW(IME_RECOGNITION_ADDR(match))=0;IB(IME_MODE_ADDR(count))=60;IB(IME_MODE_ADDR(page))=0;
    }
    unsigned mode=IW(IME_MODE_ADDR(mode));
    if(mode==BIM_IME_SHOUXIE||mode==BIM_IME_QPSHOUXIE){
        IB(BBK_IO_POINTER_SAMPLING_MODE)=1;IW(IME_WINDOW_ADDR(area))=mode==BIM_IME_SHOUXIE?0:1;
        native_pen_SetWord5fb8(mode==BIM_IME_SHOUXIE?0:1);
        if(mode==BIM_IME_SHOUXIE)native_pen_AppendFourWords((int)IW(IME_KEY(key_areas[6].left)),
            (int)IW(IME_KEY(key_areas[6].top)),(int)IW(IME_KEY(key_areas[6].right)),(int)IW(IME_KEY(key_areas[6].bottom)));
        set_handwriting_kind(mode);IB(IME_PAINT_ADDR(redraw))=1;
    }else IB(IME_PAINT_ADDR(redraw))=(unsigned char)mode;
    struct native_gui_rectangle rectangle;
    native_gui_GetClientRect(BBK_PINNED_WINDOW,(unsigned*)&rectangle);
    unsigned y=IH(IME_KEY(panel_y)+current*2u);
    if(y!=IH(IME_KEY(panel_y)+previous*2u))
        native_gui_MoveWindow((int)BBK_PINNED_WINDOW,0,(int)y,160,220-(int)y,1);
    else native_gui_InvalidateRect(BBK_PINNED_WINDOW,&rectangle,1);
    native_gui_SetFocus(IW(IME_RECOGNITION_ADDR(owner)));
    if(BBK_STATUS_WINDOW)native_gui_SendMessage((int)BBK_STATUS_WINDOW,BIM_MSG_IMECHANGE,current+1,IW(IME_MODE_ADDR(mode)));
    if(IW(IME_RECOGNITION_ADDR(owner)))native_gui_PostMessage((int)IW(IME_RECOGNITION_ADDR(owner)),BIM_MSG_IMECHANGE,current+1,IW(IME_MODE_ADDR(mode)));
}

FN(native_gui_OpenImeWindow)
unsigned native_gui_OpenImeWindow(int owner)
{
    if(!owner)owner=(int)IW(IME_RECOGNITION_ADDR(owner));
    if(IW(IME_BOOT_ADDR(window))){
        native_gui_SendMessage((int)IW(IME_BOOT_ADDR(window)),BIM_MSG_CLOSE,0,0);
        IW(IME_BOOT_ADDR(window))=0;
    }
    native_pen_SetWord5fbc((int)native_settings_GetHandwrite()*10);
    select_mode(IW(IME_MODE_ADDR(mode)));
    if(IW(IME_BOOT_ADDR(pen_status))){
        IW(IME_BOOT_ADDR(pen_status))=(unsigned)native_gui_ime_LoadDefaultPen();
        if(IW(IME_BOOT_ADDR(pen_status))){
            unsigned current=IW(IME_MODE_ADDR(mode));
            if(native_ime_is_pen_mode(current))goto unavailable;
            IW(IME_MODE_ADDR(filter))&=~(unsigned)IME_PEN_MODES;
            if(!IW(IME_MODE_ADDR(filter))||IW(IME_MODE_ADDR(filter))==BIM_IME_GUAN)goto unavailable;
        }
    }
    return native_gui_ime_CreateMain(owner)!=~0u;
unavailable:
    if(BBK_STATUS_WINDOW)native_gui_SendMessage((int)BBK_STATUS_WINDOW,BIM_MSG_IMECHANGE,IME_MODE_COUNT,BIM_IME_GUAN);
    if(IW(IME_RECOGNITION_ADDR(owner)))native_gui_PostMessage((int)IW(IME_RECOGNITION_ADDR(owner)),BIM_MSG_IMECHANGE,IME_MODE_COUNT,BIM_IME_GUAN);
    return 0;
}

FN(native_gui_ime_CreateMain)
unsigned native_gui_ime_CreateMain(int owner)
{
    native_gui_main_create create;
    create.style=BIM_WS_VISIBLE;create.exstyle=BIM_WS_EX_TOPMOST;create.caption=IME_TITLE;
    create.menu=0;create.icon=0;create.host=(unsigned)owner;
    create.callback=native_gui_ime_MainProc;
    create.left=0;create.right=159;create.bottom=219;
    unsigned mode=IW(IME_MODE_ADDR(mode));
    if(mode==BIM_IME_SHUZI||mode==BIM_IME_ENGLISH||mode==BIM_IME_FUHAO)create.top=172;
    else if(mode==BIM_IME_GUAN){create.top=218;create.right=0;}
    else if(mode==BIM_IME_SHOUXIE)create.top=164;
    else if(mode==BIM_IME_QPSHOUXIE)create.top=184;
    else create.top=140;
    IW(IME_RECOGNITION_ADDR(available))=0;
    unsigned filter=IW(IME_MODE_ADDR(filter));
    if(filter&IME_CHINESE_CODES)IW(IME_RECOGNITION_ADDR(available))=1;
    if(filter&BIM_IME_ENGLISH)IW(IME_RECOGNITION_ADDR(available))|=2;
    if(filter&BIM_IME_SHUZI)IW(IME_RECOGNITION_ADDR(available))|=4;
    if(filter&BIM_IME_FUHAO)IW(IME_RECOGNITION_ADDR(available))|=8;
    create.background=native_gui_GetSysPixelIndex(15);create.additional_data=0;
    IW(IME_BOOT_ADDR(window))=native_gui_CreateMainWindow(&create);
    if(IW(IME_BOOT_ADDR(window))==~0u)return ~0u;
    if(native_gui_ime_GetConstructionResult()!=~0u)return IW(IME_BOOT_ADDR(window));
    BBK_PINNED_WINDOW=0;IW(IME_BOOT_ADDR(window))=0;return ~0u;
}

FN(native_gui_ime_GetConstructionResult)
unsigned native_gui_ime_GetConstructionResult(void){return IW(IME_WINDOW_ADDR(construction));}
