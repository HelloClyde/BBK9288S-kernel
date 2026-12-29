/* SPDX-License-Identifier: Apache-2.0 - original caret blink/resize ordering. */
#include "native_window_fields.h"
#include "native_gui_caret.h"
#include "native_gui_caret_dialog.h"
#include "paint_abi.h"
#include "dc_abi.h"
#include "basic_controls_abi.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static volatile NativeCaret *caret(int window)
{return *(NativeCaret *volatile*)(GUI_WINDOW_ADDR(window,auxiliary.caret));}
static void put(volatile DC *dc,volatile NativeCaret *c,unsigned inverted)
{
    native_gui_PutSavedBoxOnDC(dc,c->x,c->y,c->full_width,c->full_height,
        (unsigned)(inverted?c->inverted_pixels:c->saved_pixels));
}
static void resize(int window,int width,int height)
{
    caret(window)->full_width=width;
    caret(window)->full_height=height;
    caret(window)->image_bytes=(unsigned)width*(unsigned)height*
        (unsigned)native_gui_gal_output->bytes;
}
FN(native_gui_BlinkCaret)
unsigned native_gui_BlinkCaret(int window)
{
    if(!caret(window)||!caret(window)->visible)return 0;
    volatile DC *dc=native_gui_GetClientDC((unsigned)window);
    if(!caret(window)->drawn){put(dc,caret(window),1);caret(window)->drawn=1;}
    else{put(dc,caret(window),0);caret(window)->drawn=0;}
    native_gui_ReleaseDC(dc);
    return 1;
}
FN(native_gui_ChangeCaretSize)
unsigned native_gui_ChangeCaretSize(int window,int width,int height)
{
    if(!caret(window))return 0;
    if(width==caret(window)->full_width&&height==caret(window)->full_height)return 1;
    if(width>caret(window)->width||height>caret(window)->height||width<=0||height<=0)return 0;
    if(caret(window)->visible){
        if(caret(window)->drawn){
            volatile DC *dc=native_gui_GetClientDC((unsigned)window);
            put(dc,caret(window),0);
            resize(window,width,height);
            native_gui_internal_PrepareCaret((unsigned)caret(window));
            put(dc,caret(window),1);
            native_gui_ReleaseDC(dc);
        }else{
            resize(window,width,height);
            native_gui_internal_PrepareCaret((unsigned)caret(window));
            volatile DC *dc=native_gui_GetClientDC((unsigned)window);
            put(dc,caret(window),1);
            native_gui_ReleaseDC(dc);
            caret(window)->drawn=1;
        }
    }else resize(window,width,height);
    return 1;
}
