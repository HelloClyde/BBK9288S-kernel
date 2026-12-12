/* SPDX-License-Identifier: Apache-2.0 - native GIF control lifecycle/timer. */
#include "native_gui_gif.h"
#undef FN
#include "basic_controls_abi.h"
#include "paint_abi.h"
#include "native_runtime.h"
#include "native_runtime_console.h"
typedef struct {const u8 *gif;u8 *filename;int timer,speed;} GifControlInput;
_Static_assert(sizeof(GifControlInput)==16,"SDK GIFCTRLDATA");
unsigned native_gui_SetTimer(unsigned,unsigned,unsigned);
unsigned native_gui_KillTimer(unsigned,unsigned);
FN(native_gui_gif_proc)
int native_gui_gif_proc(int hwnd,int message,unsigned wparam,unsigned lparam)
{
    u32 control=native_gui_internal_ControlByKind((u32)hwnd);
    if(message==0x60){
        NativeGifState *state=(NativeGifState*)native_runtime_malloc(832);
        if(!state){native_runtime_printf((const char*)0x20d40a8);return -1;}
        GifControlInput *input=(GifControlInput*)W32(control,108);
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&15u;
        if(style==1){
            state->start=input->gif;state->cursor=input->gif;state->needs_header=1;state->delay=-1;
            state->unused8=0;state->timer=input->timer;W32(control,112)=(u32)state;
            native_gui_SetTimer((u32)hwnd,(u32)input->timer,1);
        }
        /* Other native styles leave this allocation unrecorded. Preserve the
         * defined allocation behavior; file-style initialization is absent
         * from the original body and remains a separately audited defect. */
    }else if(message==0x64){
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&15u;
        NativeGifState *state=(NativeGifState*)W32(control,112);
        if(style>=1 && style<=2){
            native_gui_KillTimer((u32)hwnd,(u32)state->timer);
            (void)native_gui_GetWindowStyle((u32)hwnd);native_runtime_free((u32)state);
        }
    }else if(message==0x144){
        NativeGifState *state=(NativeGifState*)W32(control,112);
        unsigned style=native_gui_GetWindowStyle((u32)hwnd)&15u;
        if(style && wparam==(u32)state->timer){
            int prior_delay=state->delay;
            if(state->start){
                volatile DC *dc=native_gui_GetClientDC((u32)hwnd);native_gui_SetInstantPaint(1);
                int result=style==1?native_gui_gif_PaintNextFrame((int)(u32)dc,0,0,0,0,state):0;
                if(result==0){if(style==1)state->cursor=state->start;state->needs_header=1;}
                else if(result==1)state->needs_header=0;
                if(state->delay!=prior_delay && state->delay>0)native_gui_desk_ResetTimer((u32)hwnd,(u32)state->timer,state->delay);
                native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
            }
        }
    }
    return native_gui_DefaultControlProc(hwnd,message,wparam,lparam);
}
