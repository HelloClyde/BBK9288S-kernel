#ifndef PRIVATE_VISIBLE_ABI_H
#define PRIVATE_VISIBLE_ABI_H
#include "paint_abi.h"
typedef struct ZNode {u32 window;struct ZNode *link;} ZNode;
typedef struct {u32 count,heap;ZNode *root;} ZList;
_Static_assert(sizeof(ZNode)==8 && sizeof(ZList)==12,"native z-order ABI prefix");
extern volatile ZList native_gui_z_normal,native_gui_z_topmost;
extern volatile Rect native_gui_visible_desktop;
extern volatile BlockHeap native_gui_visible_clip_heap,native_gui_window_clip_heap;
extern volatile u32 native_gui_menu_chain;
int native_gui_GetGDCapability(volatile DC*,unsigned);
int native_gui_SubtractRect(volatile Rect*,const volatile Rect*,const volatile Rect*);
void native_gui_internal_OuterRectToScreen(u32,volatile Rect*);
void native_gui_internal_SetWindowVisible(u32,const volatile Rect*);
void native_gui_internal_SubtractAllWindows(const volatile ZList*,u32);
void native_gui_internal_SubtractHigherWindows(const volatile ZList*,u32);
void native_gui_internal_RebuildScreenVisible(u32);
void native_gui_internal_RebuildAllVisible(void);
#endif
