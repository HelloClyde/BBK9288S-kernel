/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MENU_QUERY_PROTOCOL_H
#define NATIVE_MENU_QUERY_PROTOCOL_H

/* MenuItemInfo uses SDK words and pointer slots. Include this header after
 * either the SDK declaration or the firmware's native_gui_menu_lifecycle.h.
 * Do not cast an SDK menu item to the private 44-byte linked list record. */
#define MENU_INFO_AT(member,n) _Static_assert(__builtin_offsetof(T_GUI_MenuItemInfo,member)==(n),#member)
MENU_INFO_AT(mask,0);
MENU_INFO_AT(type,4);
MENU_INFO_AT(state,8);
MENU_INFO_AT(id,12);
MENU_INFO_AT(hSubMenu,16);
MENU_INFO_AT(hBmpChecked,20);
MENU_INFO_AT(hBmpUnchecked,24);
MENU_INFO_AT(ItemData,28);
MENU_INFO_AT(TypeData,32);
MENU_INFO_AT(cch,36);
#undef MENU_INFO_AT
_Static_assert(sizeof(T_GUI_MenuItemInfo)==40,"menu information size");

enum NativeMenuInfoMask {
    QUERY_FLAG_MII_STATE=0x01,
    QUERY_FLAG_MII_ID=0x02,
    QUERY_FLAG_MII_SUBMENU=0x04,
    QUERY_FLAG_MII_CHECKMARKS=0x08,
    QUERY_FLAG_MII_TYPE=0x10,
    QUERY_FLAG_MII_DATA=0x20
};
enum NativeMenuQuery {
    QUERY_FLAG_MN_BYPOSITION=0x0400,
    QUERY_TYPE_FLAG_MN_RADIOCHECK=0x0200,
    QUERY_STA_FLAG_MN_HILITE=0x80,
    NATIVE_MENU_LOW_NIBBLE=0x0f,
    NATIVE_MENU_RADIO_NIBBLE=0xf0
};
#endif
