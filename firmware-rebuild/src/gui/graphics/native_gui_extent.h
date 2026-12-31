/* SPDX-License-Identifier: Apache-2.0 - shared genuine SDK extent layout. */
#ifndef NATIVE_GUI_EXTENT_H
#define NATIVE_GUI_EXTENT_H
#if !defined(GUI_TOOLBAR_USE_SDK_EXTENT) && !defined(GUI_MENU_SUPPORT_USE_SDK_TYPES)
typedef struct T_GUI_Extent {int cx,cy;} T_GUI_Extent;
#endif
_Static_assert(sizeof(T_GUI_Extent)==8 && __builtin_offsetof(T_GUI_Extent,cx)==0 && __builtin_offsetof(T_GUI_Extent,cy)==4,"SDK extent two32-bit fields");
#endif
