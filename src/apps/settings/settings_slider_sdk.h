/* SPDX-License-Identifier: Apache-2.0
 * Exact SDK tagSliderCtrl field names/types, verified against the original
 * gui/guiSliderCtrl.h with C33 Clang AST. Methods are separately typed. */
#ifndef SETTINGS_SLIDER_SDK_H
#define SETTINGS_SLIDER_SDK_H
/* When included after sysGUI.h use its actual slider and rectangle.
 * Standalone firmware builds carry the same C33 field declarations. */
#ifdef _SLIDERCTRL_H_
typedef struct tagSliderCtrl SettingsSlider;
#else
#include "native_sdk_rectangle.h"
typedef struct tagSliderCtrl {
    int m_hwnd;
    unsigned int m_dwStyle;
    int m_nThumbState;
    const unsigned char * m_pBgPic;
    const unsigned char * m_pThumbPicNormal;
    const unsigned char * m_pThumbPicDown;
    unsigned int m_nID;
    int m_nPos;
    int m_nLineSize;
    int m_nPageSize;
    int m_nRangeMax;
    int m_nRangeMin;
    int m_nRangeDelta;
    int m_nChannelWidth;
    int m_nSelStart;
    int m_nSelEnd;
    unsigned int m_dwNumTics;
    unsigned int * m_pTicArray;
    struct T_GUI_Rect m_rtChannel;
    struct T_GUI_Rect m_rtThumb;
    unsigned int m_bEnable;
    void (*Destroy) ( struct tagSliderCtrl * );
    int (*GetLineSize) ( struct tagSliderCtrl * );
    int (*SetLineSize) ( struct tagSliderCtrl * , int );
    int (*GetPageSize) ( struct tagSliderCtrl * );
    int (*SetPageSize) ( struct tagSliderCtrl * , int );
    int (*GetRangeMax) ( struct tagSliderCtrl * );
    int (*GetRangeMin) ( struct tagSliderCtrl * );
    void (*GetRange) ( struct tagSliderCtrl * , int * , int * );
    void (*SetRangeMin) ( struct tagSliderCtrl * , int , unsigned int );
    void (*SetRangeMax) ( struct tagSliderCtrl * , int , unsigned int );
    void (*SetRange) ( struct tagSliderCtrl * , int , int , unsigned int );
    void (*GetSelection) ( struct tagSliderCtrl * , int * , int * );
    void (*SetSelection) ( struct tagSliderCtrl * , int , int );
    void (*GetChannelRect) ( struct tagSliderCtrl * , struct T_GUI_Rect * );
    void (*GetThumbRect) ( struct tagSliderCtrl * , struct T_GUI_Rect * );
    int (*GetPos) ( struct tagSliderCtrl * );
    void (*SetPos) ( struct tagSliderCtrl * , int );
    unsigned int (*GetNumTics) ( struct tagSliderCtrl * );
    unsigned int * (*GetTicArray) ( struct tagSliderCtrl * );
    int (*GetTic) ( struct tagSliderCtrl * , int );
    int (*GetTicPos) ( struct tagSliderCtrl * , int );
    unsigned int (*SetTic) ( struct tagSliderCtrl * , int );
    void (*SetTicFreq) ( struct tagSliderCtrl * , int );
    int (*GetBuddy) ( struct tagSliderCtrl * , unsigned int );
    int (*SetBuddy) ( struct tagSliderCtrl * , int , unsigned int );
    void (*ClearSel) ( struct tagSliderCtrl * , unsigned int );
    void (*VerifyPos) ( struct tagSliderCtrl * );
    void (*ClearTics) ( struct tagSliderCtrl * , unsigned int );
    void (*Enable) ( struct tagSliderCtrl * );
    void (*Disable) ( struct tagSliderCtrl * );
} SettingsSlider;
#endif
typedef T_GUI_Rect SettingsRectangle;
_Static_assert(sizeof(SettingsRectangle)==16,"SDK rectangle");
_Static_assert(sizeof(SettingsSlider)==228,"SDK SliderCtrl allocation");
_Static_assert(offsetof(SettingsSlider,SetRange)==148,"range callback slot");
_Static_assert(offsetof(SettingsSlider,SetPos)==172,"position callback slot");
#endif
