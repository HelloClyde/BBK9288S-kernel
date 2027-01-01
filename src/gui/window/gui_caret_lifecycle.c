/* SPDX-License-Identifier: Apache-2.0 - original allocation and desktop ownership. */
#include "native_desktop_caret.h"
#include "native_window_fields.h"
#include "native_gui_caret.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#include "dc_abi.h"
#define CARET_FN(n) __attribute__((used,noinline,section(".c_" #n)))
static volatile NativeCaret *caret(int window)
{return *(NativeCaret *volatile*)(GUI_WINDOW_ADDR(window,auxiliary.caret));}
static void set_caret(int window,unsigned value)
{*(volatile unsigned*)(GUI_WINDOW_ADDR(window,auxiliary.caret))=value;}
CARET_FN(native_gui_CreateCaret)
unsigned native_gui_CreateCaret(int window,T_GUI_Bitmap *bitmap,int width,int height)
{
    if(!caret(window)){
        unsigned allocation=native_runtime_malloc(sizeof(NativeCaret));
        set_caret(window,allocation);
        if(!allocation)return 0;
        caret(window)->bitmap=bitmap;
        if(bitmap){width=bitmap->wWidth;height=bitmap->wHeight;}
        caret(window)->width=width;caret(window)->height=height;
        caret(window)->full_width=width;caret(window)->full_height=height;
        volatile NativeCaret *current=caret(window);
        current->image_bytes=(unsigned)width*(unsigned)height*(unsigned)native_gui_gal_output->bytes;
        unsigned pixels=native_runtime_malloc(caret(window)->image_bytes);
        caret(window)->saved_pixels=(unsigned char*)pixels;
        if(!pixels)return 0;
        pixels=native_runtime_malloc(caret(window)->image_bytes);
        caret(window)->inverted_pixels=(unsigned char*)pixels;
        if(!pixels)return 0;
        /* Preserve the original reachable allocations and return ordering. */
        current=caret(window);
        if(!current->saved_pixels || !current->inverted_pixels){
            native_runtime_free((unsigned)caret(window));set_caret(window,0);return 0;
        }
        current=caret(window);current->y=0;current->x=0;
        caret(window)->visible=0;caret(window)->drawn=0;
        caret(window)->owner=window;caret(window)->blink_interval=DESK_CARET_DEFAULT_INTERVAL;
    }
    native_gui_SendMessage(0,DESK_CARET_CREATE,(unsigned)window,0);
    return 1;
}
CARET_FN(native_gui_DestroyCaret)
unsigned native_gui_DestroyCaret(int window)
{
    if(!caret(window))return 0;
    native_runtime_free((unsigned)caret(window)->saved_pixels);
    native_runtime_free((unsigned)caret(window)->inverted_pixels);
    native_runtime_free((unsigned)caret(window));
    native_gui_SendMessage(0,DESK_CARET_DESTROY,(unsigned)window,0);
    return 1;
}
CARET_FN(native_gui_ActiveCaret)
unsigned native_gui_ActiveCaret(int window)
{
    if(!caret(window))return 0;
    native_gui_SendMessage(0,DESK_CARET_CREATE,(unsigned)window,0);return 1;
}
CARET_FN(native_gui_SetCaretBlinkTime)
unsigned native_gui_SetCaretBlinkTime(int window,unsigned interval)
{
    if(!caret(window))return 0;
    if(interval<DESK_CARET_MIN_INTERVAL)interval=DESK_CARET_MIN_INTERVAL;
    caret(window)->blink_interval=interval;
    native_gui_SendMessage(0,DESK_CARET_CREATE,(unsigned)window,0);return 1;
}
