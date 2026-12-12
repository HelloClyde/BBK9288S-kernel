#ifndef NATIVE_GUI_MENU_POPUP_H
#define NATIVE_GUI_MENU_POPUP_H
#include "paint_abi.h"
#include "gui_menu_records.h"
typedef struct native_gui_menu_track {
    int left,top,right,bottom;
    volatile native_gui_menu_item *menu;
    unsigned menu_bar;
    int bar_index;
    volatile native_gui_menu_item *selected;
    unsigned window,flags;
    void *saved;
    struct native_gui_menu_track *previous,*next;
} native_gui_menu_track;
_Static_assert(sizeof(native_gui_menu_track)==52 && offsetof(native_gui_menu_track,menu)==16 && offsetof(native_gui_menu_track,menu_bar)==20 && offsetof(native_gui_menu_track,bar_index)==24 && offsetof(native_gui_menu_track,selected)==28 && offsetof(native_gui_menu_track,saved)==40 && offsetof(native_gui_menu_track,previous)==44 && offsetof(native_gui_menu_track,next)==48,"actual desktop menu-track record");
void native_gui_menu_LayoutPopup(volatile native_gui_menu_track*);
T_GUI_Bitmap *native_gui_menu_CheckBitmap(const volatile native_gui_menu_item*);
T_GUI_Bitmap *native_gui_menu_ArrowBitmap(const volatile native_gui_menu_item*);
volatile native_gui_menu_track *native_gui_menu_HitTrack(volatile native_gui_menu_track*,int,int);
volatile native_gui_menu_item *native_gui_menu_HitItem(volatile native_gui_menu_track*,int,int);
int native_gui_menu_OpenChild(volatile native_gui_menu_track*,unsigned,int,int);
volatile native_gui_menu_item *native_gui_menu_NextPopup(volatile native_gui_menu_track*,volatile native_gui_menu_item*);
volatile native_gui_menu_item *native_gui_menu_PreviousNode(volatile native_gui_menu_item*,volatile native_gui_menu_item*);
volatile native_gui_menu_item *native_gui_menu_PrevPopup(volatile native_gui_menu_track*,volatile native_gui_menu_item*);
int native_gui_menu_ItemY(volatile native_gui_menu_track*,volatile native_gui_menu_item*);
void native_gui_menu_PaintPopup(volatile native_gui_menu_track*);
void native_gui_menu_PaintSelected(volatile native_gui_menu_track*,volatile native_gui_menu_item*,int);
void native_gui_menu_EndTrack(volatile native_gui_menu_track*);
void native_gui_menu_Key(volatile native_gui_menu_track*,int,int,unsigned);
void native_gui_menu_MouseMove(volatile native_gui_menu_track*,int,int);
int native_gui_menu_MouseDown(volatile native_gui_menu_track*,int,int,int);
unsigned native_gui_menu_MouseUp(volatile native_gui_menu_track*,int,int,int);
unsigned native_gui_desk_MenuDispatch(unsigned,unsigned,unsigned,unsigned);
void native_gui_WindowToScreen(int,int*,int*);
#endif
