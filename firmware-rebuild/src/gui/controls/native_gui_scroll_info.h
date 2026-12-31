/* SPDX-License-Identifier: Apache-2.0 - canonical spelling of the SDK ScrollInfo. */
#ifndef NATIVE_GUI_SCROLL_INFO_H
#define NATIVE_GUI_SCROLL_INFO_H
#include <stddef.h>
#ifndef NATIVE_GUI_SCROLL_INFO_SDK_DEFINED
typedef struct T_GUI_ScrollInfo {
    unsigned cbSize,fMask;
    int nMin,nMax;
    unsigned nPage;
    int nPos,nTrackPos;
} T_GUI_ScrollInfo;
#endif
_Static_assert(sizeof(T_GUI_ScrollInfo)==28 && offsetof(T_GUI_ScrollInfo,fMask)==4 &&
    offsetof(T_GUI_ScrollInfo,nMin)==8 && offsetof(T_GUI_ScrollInfo,nMax)==12 &&
    offsetof(T_GUI_ScrollInfo,nPage)==16 && offsetof(T_GUI_ScrollInfo,nPos)==20 &&
    offsetof(T_GUI_ScrollInfo,nTrackPos)==24,"SDK ScrollInfo ABI");
#endif
