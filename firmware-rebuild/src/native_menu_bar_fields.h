/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MENU_BAR_FIELDS_H
#define NATIVE_MENU_BAR_FIELDS_H
#include <stddef.h>
#include "native_gui_menu_paint.h"

/* Mirrors the 20-byte menu-bar pool in gui_lifecycle_registries.c.
 * +8/+12 belong to MenuHover. Creation only writes both tags and first;
 * do not initialize the other members as a side effect of using this type. */
struct NativeMenuBarFields {
    unsigned short kind,subkind;
    unsigned owner;
    int hover_index;
    unsigned hover_state;
    unsigned first;
};
#define MENU_BAR_OFFSET(member) offsetof(struct NativeMenuBarFields,member)
#define MENU_ITEM_OFFSET(member) offsetof(native_gui_menu_item,member)
enum NativeMenuTag {
    NATIVE_MENU_TAG=2,
    NATIVE_MENU_BAR=33,
    NATIVE_MENU_POPUP=34,
    NATIVE_MENU_ITEM=35
};
#define MENU_POPUP_FIRST MENU_ITEM_OFFSET(child)
_Static_assert(MENU_ITEM_OFFSET(kind)==0 &&
               sizeof(((native_gui_menu_item*)0)->kind)==2*sizeof(short) &&
               MENU_ITEM_OFFSET(item_data)==24,"menu tag pair and item data");
_Static_assert(sizeof(struct NativeMenuBarFields)==20 &&
               MENU_BAR_OFFSET(kind)==0 && MENU_BAR_OFFSET(subkind)==2 &&
               MENU_BAR_OFFSET(owner)==4 && MENU_BAR_OFFSET(hover_index)==8 &&
               MENU_BAR_OFFSET(hover_state)==12 && MENU_BAR_OFFSET(first)==16,
               "menu bar owner, mouse hover and first item");
_Static_assert(MENU_ITEM_OFFSET(flags)==4 && MENU_ITEM_OFFSET(text)==28 &&
               MENU_POPUP_FIRST==36 && MENU_ITEM_OFFSET(next)==40,
               "popup header aliases of the menu item record");
#endif
