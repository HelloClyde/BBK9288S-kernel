/* SPDX-License-Identifier: Apache-2.0 - partial IME state core, not accepted.
 * Full GUI, mouse-hook and PEN consumers must close before family validation. */
#include "native_gui_window_calls.h"
#include "native_shell_windows.h"
#include "native_pen_capture_ram.h"
#include "native_ime_state_ram.h"
#include "paint_abi.h"
#include "native_gui_ime.h"
unsigned char native_settings_GetHandwrite(void);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define IW(a) (*(volatile unsigned*)(a))
#define IB(a) (*(volatile unsigned char*)(a))
#define IH(a) (*(volatile unsigned short*)(a))

FN(native_gui_InitIme)
void native_gui_InitIme(void)
{
    if(IB(IME_BOOT_ADDR(initialized)))return;
    IW(IME_RECOGNITION_ADDR(control))=0;IB(IME_MODE_ADDR(layout))=1;IB(IME_MODE_ADDR(alternate))=0;
    IH(IME_MODE_ADDR(selection))=0;IW(IME_MODE_ADDR(mode))=0;IB(IME_BOOT_ADDR(length))=0;
    IB(IME_MODE_ADDR(page))=0;IW(IME_BOOT_ADDR(window))=0;IW(IME_RECOGNITION_ADDR(owner))=0;
    for(unsigned i=0;i<=10;++i)IH(IME_CANDIDATES_ADDR+i*2u)=0;
    /* The delayed back edge targets E1BA, after the r6=0 assignment E1B6;
     * r6 stays zero through the entire seven-byte clear loop. */
    for(unsigned i=0;i<=6;++i)IB(IME_CODE_ADDR+i)=0;
    native_pen_ResetState();unsigned value=native_settings_GetHandwrite();
    native_pen_SetWord5fbc((int)(value*10u));IB(IME_BOOT_ADDR(initialized))=1;
}
FN(native_gui_SetImeFilter)
void native_gui_SetImeFilter(int value){IW(IME_MODE_ADDR(filter))=(unsigned)value;}
FN(native_gui_GetCurIme)
int native_gui_GetCurIme(void){return(int)IW(IME_MODE_ADDR(mode));}
FN(native_gui_GetImeFilter)
int native_gui_GetImeFilter(void){return(int)IW(IME_MODE_ADDR(filter));}
FN(native_gui_GetImeWindowRect)
void native_gui_GetImeWindowRect(T_GUI_Rect *out)
{if(IW(IME_BOOT_ADDR(window)))native_gui_GetClientRect(BBK_PINNED_WINDOW,(unsigned*)out);}

FN(native_pen_ResetState)
void native_pen_ResetState(void)
{
    IW(PEN_STATE_ADDR(loaded))=0;IW(PEN_STATE_ADDR(region_count))=0;IW(PEN_STATE_ADDR(full_screen))=1;
    IW(PEN_STATE_ADDR(release_delay))=500;IW(PEN_STATE_ADDR(recognition_mask))=512;IW(PEN_STATE_ADDR(model_data))=0;
}
FN(native_pen_SetWord5fb8)
void native_pen_SetWord5fb8(int value){IW(PEN_STATE_ADDR(full_screen))=(unsigned)value;}
FN(native_pen_SetWord5fbc)
void native_pen_SetWord5fbc(int value){IW(PEN_STATE_ADDR(release_delay))=(unsigned)value;}
FN(native_pen_AppendFourWords)
void native_pen_AppendFourWords(int a,int b,int c,int d)
{
    unsigned count=IW(PEN_STATE_ADDR(region_count));if(count==BBK_PEN_REGIONS)return;
    unsigned destination=PEN_REGION_ADDR(count);
    IW(destination)=(unsigned)a;IW(destination+4u)=(unsigned)b;
    IW(destination+8u)=(unsigned)c;IW(destination+12u)=(unsigned)d;
    IW(PEN_STATE_ADDR(region_count))=count+1u;
}
FN(native_pen_ContextSetWord1648)
int native_pen_ContextSetWord1648(unsigned value,volatile void *context)
{*(volatile unsigned*)((unsigned)context+offsetof(native_pen_context,model.field112))=(unsigned short)value;return 0;}

__attribute__((used,aligned(4),section(".bss.native_ime_selector")))
__typeof__(native_ime_selector) native_ime_selector;
_Static_assert(sizeof(native_ime_selector)==76,"native_ime_selector extent");

__attribute__((used,aligned(1),section(".bss.native_ime_capture")))
__typeof__(native_ime_capture) native_ime_capture;
_Static_assert(sizeof(native_ime_capture)==1,"native_ime_capture extent");

__attribute__((used,aligned(4),section(".bss.native_ime_recognition")))
__typeof__(native_ime_recognition) native_ime_recognition;
_Static_assert(sizeof(native_ime_recognition)==44,"native_ime_recognition extent");

__attribute__((used,aligned(4),section(".bss.native_ime_candidates")))
__typeof__(native_ime_candidates) native_ime_candidates;
_Static_assert(sizeof(native_ime_candidates)==22,"native_ime_candidates extent");

__attribute__((used,aligned(4),section(".bss.native_ime_strokes")))
__typeof__(native_ime_strokes) native_ime_strokes;
_Static_assert(sizeof(native_ime_strokes)==12,"native_ime_strokes extent");

__attribute__((used,aligned(4),section(".bss.native_ime_code")))
__typeof__(native_ime_code) native_ime_code;
_Static_assert(sizeof(native_ime_code)==7,"native_ime_code extent");

__attribute__((used,aligned(4),section(".bss.native_ime_mode")))
__typeof__(native_ime_mode) native_ime_mode;
_Static_assert(sizeof(native_ime_mode)==16,"native_ime_mode extent");

__attribute__((used,aligned(2),section(".bss.native_ime_paint")))
__typeof__(native_ime_paint) native_ime_paint;
_Static_assert(sizeof(native_ime_paint)==2,"native_ime_paint extent");

__attribute__((used,aligned(4),section(".bss.native_ime_window")))
__typeof__(native_ime_window) native_ime_window;
_Static_assert(sizeof(native_ime_window)==16,"native_ime_window extent");

__attribute__((used,aligned(4),section(".bss.native_ime_startup")))
__typeof__(native_ime_startup) native_ime_startup;
_Static_assert(sizeof(native_ime_startup)==84,"native_ime_startup extent");
