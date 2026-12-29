#ifndef PRIVATE_DESKTOP_ABI_H
#define PRIVATE_DESKTOP_ABI_H
#include "native_recovered_calls.h"
#include "visible_abi.h"
extern volatile u32 native_gui_desk_active,native_gui_desk_pinned,native_gui_desk_menu;
extern volatile u32 native_gui_desk_context[4];
typedef struct {u32 window,id,interval,elapsed;} GuiTimer;
_Static_assert(sizeof(GuiTimer)==16 && offsetof(GuiTimer,id)==4 &&
               offsetof(GuiTimer,interval)==8 && offsetof(GuiTimer,elapsed)==12,"GUI timer ABI");
#include "native_gui_queue_state.h"
extern volatile GuiTimer *volatile native_gui_desk_timers[QUEUE_TIMER_SLOTS];
extern volatile u8 native_gui_desk_timer_gate;
extern volatile u8 native_gui_desk_timer_enabled;
extern volatile u32 native_gui_desk_excluded[3];
extern volatile u32 native_gui_desk_preprocessor,native_gui_desk_hover,native_gui_desk_host_root;
#include "native_gui_locale.h"
extern volatile u32 native_gui_desk_tick_previous,native_gui_desk_tick_accum,native_gui_desk_tick_last,native_gui_desk_tick_now;
extern volatile u32 native_gui_desk_help_window,native_gui_desk_help_timeout,native_gui_desk_private_dc;
typedef struct {
    u32 hover_window;
    u32 pressed_window; /* UINT32_MAX after reset, zero after pressing the desktop. */
    u32 hit_code;
} DeskPointerState;
_Static_assert(sizeof(DeskPointerState)==12 && offsetof(DeskPointerState,pressed_window)==4 &&
               offsetof(DeskPointerState,hit_code)==8,"desktop mouse state");
extern volatile DeskPointerState native_gui_desk_input_context;
/* The desktop tests the vpBits pointer itself and unloads the bitmap
 * through its base. No ownership is inferred for the following field. */
struct NativeDesktopBitmapPrefix {
    int type, width, height, width_bytes;
    unsigned char planes, bits_per_pixel;
    void *pixels;
};
_Static_assert(__builtin_offsetof(struct NativeDesktopBitmapPrefix,pixels)==20,"desktop pixels");
extern volatile struct NativeDesktopBitmapPrefix native_gui_desk_bitmap_payload;
#include "native_gui_hook_calls.h"
typedef native_proc4 DeskProc;

#define RAW16(a) (*(volatile unsigned short*)(a))
#define RAW8(a) (*(volatile u8*)(a))
#define DRAWABLE(w) ((GUI_WINDOW_WORD(w,style)&0x08000000u)!=0)
#include "native_runtime_bytes.h"
#include "native_gui_message_calls.h"
int native_gui_BroadcastMessage(int,u32,u32);
volatile DC *native_gui_CreatePrivateDC(u32);
void native_gui_DeletePrivateDC(volatile DC*);
void native_gui_internal_SubtractFromList(const volatile ZList*,const volatile Rect*);
void native_gui_internal_SubtractFromScreen(const volatile Rect*);
void native_gui_internal_SubtractLowerWindows(const volatile ZList*,u32,const volatile Rect*);
int native_gui_desktop_proc(int,int,u32,u32);
void native_gui_desk_ScreenRectToClient(u32,const volatile Rect*,volatile Rect*);
void native_gui_desk_ScreenRectToOuter(u32,const volatile Rect*,volatile Rect*);
void native_gui_desk_ClientRectToScreen(u32,const volatile Rect*,volatile Rect*);
void native_gui_desk_ClientBoundsToScreen(u32,volatile Rect*);
void native_gui_desk_OccludeNormal(u32);
void native_gui_desk_OccludeTopmost(u32);
u32 native_gui_desk_IsFront(u32);
u32 native_gui_desk_Activate(u32);
void native_gui_desk_InitVisible(u32);
void native_gui_desk_InitInvalid(u32);
void native_gui_desk_ListPush(volatile ZList*,volatile ZNode*);
void native_gui_desk_ListRemove(volatile ZList*,u32);
int native_gui_desk_IsExcluded(u32);
u32 native_gui_desk_FirstVisible(void);
void native_gui_desk_AdvanceTimers(unsigned);
unsigned native_gui_desk_SetTimer(u32,unsigned,int);
unsigned native_gui_desk_KillTimer(u32,unsigned);
unsigned native_gui_desk_ResetTimer(u32,unsigned,int);
unsigned native_gui_desk_IsTimerInstalled(u32,unsigned);
u32 native_gui_desk_CloseMenu(void);
u32 native_gui_desk_CheckQuit(u32);
#include "native_gui_window_lifecycle_api.h"
__attribute__((noreturn)) void native_runtime_ExitProcess(int);
#include "native_gui_system_charset.h"
int native_gui_PtInRect(const volatile Rect*,int,int);
void native_gui_desk_MoveToFront(volatile ZList*,u32);
void native_gui_desk_SetAncestorFocus(u32,unsigned);
u32 native_gui_desk_FallbackActive(void);
u32 native_gui_desk_Pin(u32);
u32 native_gui_desk_Unpin(u32);
u32 native_gui_desk_PinnedDialog(u32,u32);
u32 native_gui_desk_PinnedAction(u32);
unsigned native_gui_desk_FindInputFilter(void);
u32 native_gui_desk_RegisterFilter(u32,native_proc4);
u32 native_gui_desk_RegisterInputFilter(u32,native_proc4);
u32 native_gui_desk_UnregisterFilter(unsigned);
void native_gui_desk_NotifyFilters(u32,u32,u32,u32);
unsigned native_gui_desk_InputFilter(u32,u32,u32,u32);
u32 native_gui_desk_WindowAt(int,int);
u32 native_gui_desk_Keyboard(unsigned,u32,u32);
u32 native_gui_desk_PostBroadcast(u32);
unsigned native_gui_desk_NormalAbove(u32,u32);
void native_gui_desk_InsertNormal(u32);
void native_gui_desk_InsertTopmost(u32);
u32 native_gui_desk_Show(u32,unsigned);
void native_gui_desk_HostedAppend(u32,u32);
void native_gui_desk_HostedRemove(u32,u32);
void native_gui_desk_RootHostedAppend(u32,u32);
void native_gui_desk_RootHostedRemove(u32,u32);
u32 native_gui_desk_AttachMain(u32,u32);
u32 native_gui_desk_DetachMain(u32);
u32 native_gui_desk_AttachChild(u32,u32);
u32 native_gui_desk_DetachChild(u32,u32);
void native_gui_desk_RebuildLower(const volatile ZList*,u32,const volatile Rect*);
void native_gui_desk_RebuildNormal(const volatile ZList*,const volatile Rect*);
u32 native_gui_desk_HideNormal(u32);
u32 native_gui_desk_HideTopmost(u32);
u32 native_gui_desk_Hide(u32);
unsigned native_gui_desk_InvalidateCovered(const volatile ZList*,u32,const volatile Rect*);
void native_gui_desk_InvalidateNormalCovered(u32);
void native_gui_desk_InvalidateTopmostCovered(u32);
void native_gui_desk_OccludeMenu(const volatile Rect*);
u32 native_gui_desk_PushMenu(u32);
u32 native_gui_desk_PopMenu(u32);
unsigned native_gui_desk_RedrawRects(u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
unsigned native_gui_desk_RedrawWindow(u32,const volatile Rect*,const volatile Rect*,const volatile Rect*);
u32 native_gui_desk_Raise(u32,unsigned,u32);
void native_gui_desk_OffsetSiblings(u32,int,int);
u32 native_gui_desk_Manager(unsigned,u32,u32);
u32 native_gui_desk_Mouse(unsigned,u32,int,int);
u32 native_gui_desk_ScrollClient(u32,u32);
void native_gui_desk_MoveMain(u32,u32);
void native_gui_desk_InitBackground(void);
void native_gui_UnloadBitmap(u32);
u32 native_gui_class_lookup(u32);
volatile ClipState *native_gui_internal_WindowClipState(u32);
volatile DC *native_gui_GetDC(u32);
volatile DC *native_gui_CreateCompatibleDC(volatile DC*);
void native_gui_DeleteCompatibleDC(volatile DC*);
#endif
