/* SPDX-License-Identifier: Apache-2.0 - original caret save/restore ordering. */
#include "native_window_fields.h"
#include "native_gui_caret.h"
#include "paint_abi.h"
#include "basic_controls_abi.h"
#define CARET_FN(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_gui_CheckInstantPaint(void);
static volatile NativeCaret *caret(int window)
{return *(NativeCaret *volatile*)(GUI_WINDOW_ADDR(window,auxiliary.caret));}
static void put(volatile DC *dc,volatile NativeCaret *c,unsigned inverted)
{native_gui_PutSavedBoxOnDC(dc,c->x,c->y,c->full_width,c->full_height,(unsigned)(inverted?c->inverted_pixels:c->saved_pixels));}
CARET_FN(native_gui_HideCaret)
unsigned native_gui_HideCaret(int window)
{
    if(!caret(window) || !caret(window)->visible)return 0;
    caret(window)->visible=0;
    if(caret(window)->drawn){
        caret(window)->drawn=0;
        volatile DC *dc=native_gui_GetClientDC((unsigned)window);
        put(dc,caret(window),0);native_gui_ReleaseDC(dc);
    }
    return 1;
}
CARET_FN(native_gui_ShowCaret)
unsigned native_gui_ShowCaret(int window)
{
    if(!caret(window) || caret(window)->visible)return 0;
    caret(window)->visible=1;
    native_gui_internal_PrepareCaret((unsigned)caret(window));
    if(!caret(window)->drawn){
        volatile DC *dc=native_gui_GetClientDC((unsigned)window);
        put(dc,caret(window),1);native_gui_ReleaseDC(dc);caret(window)->drawn=1;
    }
    return 1;
}
CARET_FN(native_gui_SetCaretPos)
unsigned native_gui_SetCaretPos(int window,int x,int y)
{
    unsigned old_paint=native_gui_CheckInstantPaint();
    if(!caret(window))return 0;
    native_gui_SetInstantPaint(1);
    if(caret(window)->visible){
        if(caret(window)->drawn){
            volatile DC *dc=native_gui_GetClientDC((unsigned)window);put(dc,caret(window),0);
            caret(window)->x=x;caret(window)->y=y;native_gui_internal_PrepareCaret((unsigned)caret(window));
            put(dc,caret(window),1);native_gui_ReleaseDC(dc);
        }else{
            caret(window)->x=x;caret(window)->y=y;native_gui_internal_PrepareCaret((unsigned)caret(window));
            volatile DC *dc=native_gui_GetClientDC((unsigned)window);put(dc,caret(window),1);
            native_gui_ReleaseDC(dc);caret(window)->drawn=1;
        }
    }else{
        caret(window)->x=x;
        Rect client;native_gui_GetClientRect((unsigned)window,(unsigned*)&client);
        int height=caret(window)->full_height;
        /* Preserve the factory's unusual hidden-caret boundary adjustment. */
        if(y<=client.bottom && add32(y,height)>client.bottom)caret(window)->y=add32(client.bottom,height);
        else if(y<client.top && add32(y,height)>=client.top)caret(window)->y=sub32(y,height);
        else caret(window)->y=y;
    }
    native_gui_SetInstantPaint(old_paint);return 1;
}
