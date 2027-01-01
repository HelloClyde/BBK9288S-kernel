/* SPDX-License-Identifier: Apache-2.0
 * Settings window state in uninitialized RAM. The preference record, the
 * three saved brightness bytes and the initialized Options block live apart. */
#ifndef NATIVE_SETTINGS_WINDOWS_H
#define NATIVE_SETTINGS_WINDOWS_H
#include <stddef.h>
#include "native_input_calibration.h"
#include "native_sdk_rectangle.h"

struct SettingsMenuState {
    unsigned list;
    unsigned selection_address; /* one word, owned by the parent window */
};
struct CalibrationCursor {
    native_input_sample current,previous;
};
struct CalibrationPoints {
    /* Display order and acquisition order are both 0,2,1. */
    native_input_sample targets[3],samples[3];
};
struct OptionLabelState {
    unsigned selection_address; /* borrowed from SettingsMenuState */
    /* Span to the next known word, not a bound on formatted text. */
    unsigned char label_storage[40];
    unsigned focus;
    unsigned short x,y;
};
struct OptionValueState {
    unsigned value,font;
};
struct OptionGeometry {
    T_GUI_Rect single,primary,secondary,thumb;
};

#define SETTINGS_OFFSET(t,f,n) _Static_assert(offsetof(struct t,f)==(n),#t "." #f)
_Static_assert(sizeof(struct SettingsMenuState)==8, "menu state");
SETTINGS_OFFSET(SettingsMenuState,list,0);
SETTINGS_OFFSET(SettingsMenuState,selection_address,4);
_Static_assert(sizeof(struct CalibrationCursor)==8, "cursor pair");
SETTINGS_OFFSET(CalibrationCursor,previous,4);
_Static_assert(sizeof(struct CalibrationPoints)==24, "calibration points");
SETTINGS_OFFSET(CalibrationPoints,samples,12);
_Static_assert(sizeof(struct OptionLabelState)==52, "label and selection");
SETTINGS_OFFSET(OptionLabelState,label_storage,4);
SETTINGS_OFFSET(OptionLabelState,focus,44);
SETTINGS_OFFSET(OptionLabelState,x,48);
SETTINGS_OFFSET(OptionLabelState,y,50);
_Static_assert(sizeof(struct OptionValueState)==8, "binary value and font");
SETTINGS_OFFSET(OptionValueState,font,4);
_Static_assert(sizeof(struct OptionGeometry)==64, "slider rectangles");
SETTINGS_OFFSET(OptionGeometry,primary,16);
SETTINGS_OFFSET(OptionGeometry,secondary,32);
SETTINGS_OFFSET(OptionGeometry,thumb,48);
_Static_assert(offsetof(T_GUI_Rect,top)==4 && offsetof(T_GUI_Rect,right)==8 &&
               offsetof(T_GUI_Rect,bottom)==12, "rectangle fields");
#undef SETTINGS_OFFSET

/* The linker checks the NOLOAD objects against these fixed views. */
#define SETTINGS_MENU (*(volatile struct SettingsMenuState *)0x22f8574u)
#define CALIBRATION_CURSOR (*(volatile struct CalibrationCursor *)0x22f857cu)
#define OPTION_LABEL (*(volatile struct OptionLabelState *)0x22f8590u)
#define OPTION_RELEASE_WORD (*(volatile unsigned *)0x22f85e4u)
#define OPTION_STATE (*(volatile struct OptionValueState *)0x22f85f0u)
#define OPTION_GEOMETRY (*(volatile struct OptionGeometry *)0x22f85fcu)
#define CALIBRATION_POINTS (*(volatile struct CalibrationPoints *)0x22f8640u)
#endif
