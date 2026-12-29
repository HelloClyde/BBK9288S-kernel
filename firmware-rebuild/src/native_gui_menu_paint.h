#ifndef NATIVE_GUI_MENU_PAINT_H
#define NATIVE_GUI_MENU_PAINT_H
#include "native_gui_bitmap.h"
#include "native_gui_rectangles.h"
void native_gui_FillBoxWithBitmap(int,int,int,int,int,T_GUI_Bitmap*);
typedef struct native_gui_menu_item {
    unsigned kind,flags,state,id;
    T_GUI_Bitmap *image_a,*image_b;
    unsigned item_data; /* T_GUI_MenuItemInfo.ItemData, mask 0x20. */
    const signed char *text;
    int cached_width;
    /* For an item, hSubMenu (mask 4). On a popup header this
     * word holds its first item. The menu bar uses a different layout. */
    unsigned child;
    struct native_gui_menu_item *next;
} native_gui_menu_item;
typedef struct native_gui_menu_size {int width,height;} native_gui_menu_size;
_Static_assert(sizeof(native_gui_menu_item)==44&&__builtin_offsetof(native_gui_menu_item,text)==28&&__builtin_offsetof(native_gui_menu_item,cached_width)==32&&__builtin_offsetof(native_gui_menu_item,next)==40,"native menu item record fields");
void native_gui_menu_BarItemSize(volatile native_gui_menu_item*,volatile native_gui_menu_size*);
void native_gui_menu_PaintItem(int,const volatile native_gui_menu_item*,int,int,int,int);
void native_gui_menu_Paint(unsigned,int,const volatile native_gui_rectangle*);
#endif
