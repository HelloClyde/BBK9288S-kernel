/* SPDX-License-Identifier: Apache-2.0 - native GIF control lifecycle/timer. */
#include "native_gui_core_resources.h"
#include "native_gui_gif.h"
#undef FN
#include "basic_controls_abi.h"
#include "paint_abi.h"
#include "native_window_fields.h"
#include "native_runtime.h"
#include "native_runtime_console.h"
/* The SDK advertises a file style and a speed field. The original
 * control initializes memory images only and uses TimerID for dispatch. */
#ifdef GUI_GIF_CONTROL_USE_SDK_TYPES
typedef T_GUI_GIFCTRLDATA GifControlInput;
enum {
    GIF_MEMORY=STY_GIFCTRL_GIFMEMORY, GIF_FILE=STY_GIFCTRL_GIFFILE,
    GIF_STYLE_MASK=STY_GIFCTRL_TYPEMASK,
    GIF_CREATE=MSG_CREATE, GIF_DESTROY=MSG_DESTROY, GIF_TIMER=MSG_TIMER
};
#else
typedef struct {const u8 *gifptr;u8 *spNameFile;int TimerID,speed;} GifControlInput;
enum {
    GIF_MEMORY=1, GIF_FILE=2, GIF_STYLE_MASK=15,
    GIF_CREATE=0x60, GIF_DESTROY=0x64, GIF_TIMER=0x144
};
#endif
_Static_assert(sizeof(GifControlInput)==16 && offsetof(GifControlInput,gifptr)==0 &&
               offsetof(GifControlInput,spNameFile)==4 && offsetof(GifControlInput,TimerID)==8 &&
               offsetof(GifControlInput,speed)==12,"SDK GIFCTRLDATA");
_Static_assert(GIF_MEMORY==1 && GIF_FILE==2 && GIF_STYLE_MASK==15 &&
               GIF_CREATE==0x60 && GIF_DESTROY==0x64 && GIF_TIMER==0x144,"GIF control ABI");
unsigned native_gui_SetTimer(unsigned,unsigned,unsigned);
unsigned native_gui_KillTimer(unsigned,unsigned);
FN(native_gui_gif_proc)
int native_gui_gif_proc(int hwnd,int message,unsigned wparam,unsigned lparam)
{
    u32 control=native_gui_internal_ControlByKind((u32)hwnd);
    if(message==GIF_CREATE){
        NativeGifState *state=(NativeGifState*)native_runtime_malloc(sizeof(NativeGifState));
        if(!state){native_runtime_printf((const char*)GUI_PAGE_DATA(malloc_error));return -1;}
        GifControlInput *input=(GifControlInput*)GUI_WINDOW_WORD(control,additional_data);
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&GIF_STYLE_MASK;
        if(style==GIF_MEMORY){
            state->start=input->gifptr;state->cursor=input->gifptr;state->needs_header=1;state->delay=-1;
            state->unused8=0;state->timer=input->TimerID;GUI_WINDOW_WORD(control,control_state)=(u32)state;
            native_gui_SetTimer((u32)hwnd,(u32)input->TimerID,1);
        }
        /* Other native styles leave this allocation unrecorded. Preserve the
         * defined allocation behavior; file-style initialization is absent
         * from the original body and remains a separately audited defect. */
    }else if(message==GIF_DESTROY){
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&GIF_STYLE_MASK;
        NativeGifState *state=(NativeGifState*)GUI_WINDOW_WORD(control,control_state);
        if(style>=GIF_MEMORY && style<=GIF_FILE){
            native_gui_KillTimer((u32)hwnd,(u32)state->timer);
            (void)native_gui_GetWindowStyle((u32)hwnd);native_runtime_free((u32)state);
        }
    }else if(message==GIF_TIMER){
        NativeGifState *state=(NativeGifState*)GUI_WINDOW_WORD(control,control_state);
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&GIF_STYLE_MASK;
        if(style && wparam==(u32)state->timer){
            int prior_delay=state->delay;
            if(state->start){
                volatile DC *dc=native_gui_GetClientDC((u32)hwnd);native_gui_SetInstantPaint(1);
                int result=style==GIF_MEMORY?native_gui_gif_PaintNextFrame((int)(u32)dc,0,0,0,0,state):0;
                if(result==0){if(style==GIF_MEMORY)state->cursor=state->start;state->needs_header=1;}
                else if(result==1)state->needs_header=0;
                if(state->delay!=prior_delay && state->delay>0)native_gui_desk_ResetTimer((u32)hwnd,(u32)state->timer,state->delay);
                native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
            }
        }
    }
    return native_gui_DefaultControlProc(hwnd,message,wparam,lparam);
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_gif_decoder")))
__typeof__(native_gui_gif_decoder) native_gui_gif_decoder;
_Static_assert(sizeof(native_gui_gif_decoder)==66124,"native_gui_gif_decoder RAM extent");
