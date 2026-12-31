/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_HOOK_CALLS_H
#define NATIVE_GUI_HOOK_CALLS_H
#include "native_subsystems.h"
#include "native_desktop_messages.h"

/* On C33 both SDK hook callbacks use the window procedure ABI. Hook
 * handles index the desktop's two banks and are not callback addresses. */
typedef struct {
    int owner;
    native_proc4 callback;
} native_gui_hook;
_Static_assert(offsetof(native_gui_hook,owner)==0 && sizeof(native_gui_hook)==8 &&
               offsetof(native_gui_hook,callback)==4,
               "desktop hook ABI");

/* The desktop preprocessor accepts the same four arguments as a window
 * procedure. The independent modal timeout hook takes no arguments. Each
 * global is a separate 32-bit volatile slot cleared at desktop startup. */
typedef void (*native_gui_dialog_idle)(void);
extern native_proc4 volatile native_gui_desk_preprocessor;
extern native_gui_dialog_idle volatile native_gui_idle_proc;
_Static_assert(sizeof(native_gui_desk_preprocessor)==4 &&
               sizeof(native_gui_idle_proc)==4,"desktop callback slots");
native_addr32 native_gui_desk_SetPreprocessor(native_addr32 hook);
int native_gui_RegisterDialogFunc(native_gui_dialog_idle callback);
void native_gui_UnRegisterDialogFunc(void);

/* Two disjoint owner/procedure banks. A desktop handle names a slot
 * across both banks. The selected byte is local to the input bank. */
enum {
    DESK_FILTER_COUNT=5,
    DESK_INPUT_FILTER_BASE=DESK_FILTER_COUNT,
    DESK_NO_INPUT_FILTER=255
};
typedef native_gui_hook NativeGuiFilterBank[DESK_FILTER_COUNT];
_Static_assert(sizeof(NativeGuiFilterBank)==40,"desktop hook bank");
extern volatile native_u8 native_gui_desk_input_selected;
extern volatile native_gui_hook native_gui_desk_filters[],native_gui_desk_input_filters[];
extern volatile native_addr32 native_gui_desk_capture;
native_addr32 native_gui_GetCapture(void);
native_addr32 native_gui_SetCapture(native_addr32 window);
void native_gui_ReleaseCapture(void);
int native_gui_RegisterKeyMsgHook(int window,native_proc4 hook);
int native_gui_messagebox_RegisterMouseHook(int window,native_proc4 hook);
int native_gui_messagebox_UnregisterHook(int handle);
#endif

