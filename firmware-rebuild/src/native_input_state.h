/* SPDX-License-Identifier: Apache-2.0
 * The input driver owns 128 key bytes. Only the first nine are compared
 * against the saved keys by the factory event collector. Keep the three
 * bytes after the saved keys and the screen depth unassigned.
 */
#ifndef BBK_GUI_INPUT_STATE_H
#define BBK_GUI_INPUT_STATE_H
enum { BBK_GUI_KEYS=128, BBK_GUI_KEY_COUNT=9, BBK_GUI_SCREEN_LIMIT=10 };
typedef struct {
    int type;
    unsigned time,state;
    int action,x,y;
    unsigned buttons;
} NativeGuiInputEvent;
struct BbkInputDeviceState {
    int x,y,left,right,top,bottom;
    unsigned buttons;
    unsigned char keys[BBK_GUI_KEYS];
};
struct BbkInputPosition { int current_x,current_y,previous_y; };
struct BbkInputRepeat { unsigned mouse_flags,delay,interval,next; };
struct BbkInputHistory {
    unsigned previous_buttons;
    int previous_x;
    NativeGuiInputEvent cached;
    unsigned key_flags;
};
extern volatile struct BbkInputDeviceState native_gui_live_input;
extern volatile struct BbkInputPosition native_gui_input_position;
extern volatile struct BbkInputRepeat native_gui_input_repeat;
extern volatile struct BbkInputHistory native_gui_input_history;
extern volatile unsigned char native_gui_input_previous_keys[BBK_GUI_KEY_COUNT];
extern volatile unsigned native_gui_saved_screens[BBK_GUI_SCREEN_LIMIT];
extern volatile unsigned char native_gui_screen_depth;

#define BBK_GUI_DEVICE_ADDR(m) (0x2268150u+__builtin_offsetof(struct BbkInputDeviceState,m))
#define BBK_GUI_POSITION_ADDR(m) (0x2293368u+__builtin_offsetof(struct BbkInputPosition,m))
#define BBK_GUI_REPEAT_ADDR(m) (0x2293380u+__builtin_offsetof(struct BbkInputRepeat,m))
#define BBK_GUI_PREVIOUS_KEYS_ADDR 0x2293374u
#define BBK_GUI_SAVED_SLOT(i) (0x2293340u+sizeof(native_gui_saved_screens[0])*(i))
_Static_assert(sizeof(NativeGuiInputEvent)==28,"original 28-byte event");
_Static_assert(sizeof(native_gui_live_input)==156 && BBK_GUI_DEVICE_ADDR(keys)==0x226816cu,"keyboard state");
_Static_assert(BBK_GUI_DEVICE_ADDR(keys)+sizeof(native_gui_live_input.keys)==0x22681ecu,"device end");
_Static_assert(sizeof(native_gui_input_position)==12 && BBK_GUI_POSITION_ADDR(previous_y)==0x2293370u,"mouse state");
_Static_assert(sizeof(native_gui_input_previous_keys)==9,"saved keys");
_Static_assert(sizeof(native_gui_input_repeat)==16 && BBK_GUI_REPEAT_ADDR(next)==0x229338cu,"repeat state");
_Static_assert(sizeof(native_gui_saved_screens)==40 && BBK_GUI_SAVED_SLOT(BBK_GUI_SCREEN_LIMIT)==0x2293368u,"saved pages");
_Static_assert(sizeof(native_gui_input_history)==40 && sizeof(native_gui_screen_depth)==1,"desktop state");
#endif
