/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_GC_COLOR_H
#define NATIVE_GUI_GC_COLOR_H
#if !defined(GUI_GC_USE_SDK_COLOR_TYPES) && !defined(_GUICOMMON_H)
typedef struct {unsigned char r,g,b,a;} T_GUI_COLOR;
#endif
typedef T_GUI_COLOR GCColor;
_Static_assert(sizeof(GCColor)==4,"GAL color size");
#endif
