/* SPDX-License-Identifier: Apache-2.0
 * Original screen stack, paint consumer and keyboard reset, complete bodies. */
#include "native_gui_message_calls.h"
#include "native_desktop_messages.h"
#include "native_screen_layout.h"
#include "native_gui_system_actions.h"
#include "native_runtime.h"
#include "gui_lifecycle_input.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define U8(a) (*(volatile unsigned char*)(unsigned)(a))
#define U32(a) (*(volatile unsigned*)(unsigned)(a))
void native_gui_hw_CopyBytes(const volatile unsigned char*,volatile unsigned char*,unsigned,unsigned);
void native_gui_MemToScreen(int,int,int,int);
int native_gui_DispatchMessage(native_message*);

/* Valid depths range from zero through BBK_GUI_SCREEN_LIMIT. Each
 * slot access takes a fresh volatile depth, including after allocation.
 * Use the original unsigned byte-address arithmetic. */
static inline unsigned saved_slot_address(void)
{
    return (unsigned)native_gui_saved_screens+
        sizeof(native_gui_saved_screens[0])*(unsigned)native_gui_screen_depth;
}

FN(native_gui_SaveScreen)
unsigned char native_gui_SaveScreen(void)
{
    if(native_gui_screen_depth>=BBK_GUI_SCREEN_LIMIT)return 0;
    unsigned memory=native_runtime_malloc(BBK_LCD_PAGE_BYTES);
    U32(saved_slot_address())=memory;
    if(!memory)return 0;
    unsigned orientation=native_gui_display_backend_active;
    unsigned slot=saved_slot_address();
    unsigned source=(unsigned)(orientation==1 ? native_gui_fb_front_pixels : native_gui_fb_shadow_pixels);
    unsigned destination=U32(slot);
    native_gui_hw_CopyBytes((const volatile unsigned char*)source,
        (volatile unsigned char*)destination,BBK_LCD_PAGE_BYTES,0x77000000u);
    native_gui_screen_depth=(unsigned char)(native_gui_screen_depth+1u);
    return native_gui_screen_depth;
}
FN(native_gui_RestoreScreen)
unsigned char native_gui_RestoreScreen(void)
{
    if(!native_gui_screen_depth)return 0;
    native_gui_screen_depth=(unsigned char)(native_gui_screen_depth-1u);
    if(native_gui_display_backend_active==1){
        unsigned source=U32(saved_slot_address());
        native_gui_hw_CopyBytes((const volatile unsigned char*)source,
            native_gui_fb_front_pixels,BBK_LCD_PAGE_BYTES,0x77000000u);
        native_gui_MemToScreen(0,0,0,0);
    }else{
        unsigned source=U32(saved_slot_address());
        native_gui_hw_CopyBytes((const volatile unsigned char*)source,
            native_gui_fb_shadow_pixels,BBK_LCD_PAGE_BYTES,0x77000000u);
    }
    native_runtime_free(U32(saved_slot_address()));
    /* Factory returns the old depth; the stored depth remains decremented. */
    return (unsigned char)(native_gui_screen_depth+1u);
}
FN(native_gui_WaitPainted)
int native_gui_WaitPainted(int window)
{
    native_message message;
    while(native_gui_internal_PollMessage(&message,(native_addr32)window)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
        if(message.message==DESK_MSG_TIMEOUT)break;
    }
    return 0;
}
FN(native_gui_Sys_ClearRepeatMsg)
void native_gui_Sys_ClearRepeatMsg(void)
{
    native_gui_input_history.cached.type=0;
    volatile unsigned char *keys=(volatile unsigned char*)native_gui_lifecycle_GetKeyboardState();
    for(unsigned i=0;i<BBK_GUI_KEY_COUNT;++i){keys[i]=0;native_gui_input_previous_keys[i]=0;}
}

__attribute__((used,aligned(4),section(".bss.native_gui_saved_screens")))
__typeof__(native_gui_saved_screens) native_gui_saved_screens;
_Static_assert(sizeof(native_gui_saved_screens)==40,"native_gui_saved_screens extent");

__attribute__((used,aligned(1),section(".bss.native_gui_screen_depth")))
__typeof__(native_gui_screen_depth) native_gui_screen_depth;
_Static_assert(sizeof(native_gui_screen_depth)==1,"native_gui_screen_depth extent");
