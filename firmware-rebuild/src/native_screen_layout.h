/* SPDX-License-Identifier: Apache-2.0
 * Desktop startup data and the runtime screen dimensions. Width and height
 * are zero until the GUI task sets them. Some clients use only the low
 * halfword, so each original access retains its explicit load width.
 */
#ifndef NATIVE_SCREEN_LAYOUT_H
#define NATIVE_SCREEN_LAYOUT_H
#include "native_boot_io.h"
#include "native_input_state.h"
#include "native_ime_state_ram.h"
struct BbkScreenDimensions { int width,height; };
struct BbkDisplayState { unsigned mode; struct BbkScreenDimensions screen; };
struct BbkDesktopStartup {
    int desktop[15];
    unsigned char screen_depth,depth_padding[3];
    struct BbkInputHistory input;
    unsigned char paint_active,paint_index,poll_paint_active,poll_paint_index;
    struct BbkDisplayState display;
    int builtin_aux,ime_setup[4];
    struct BbkImeStartup ime;
};
extern volatile int native_gui_screen_width, native_gui_screen_height;
#define BBK_DESKTOP_INIT_ADDR (BBK_INITIAL_RAM+0x664u)
#define BBK_GUI_DEPTH_ADDR (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,screen_depth))
#define BBK_GUI_HISTORY_ADDR(m) (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,input.m))
_Static_assert(BBK_GUI_DEPTH_ADDR==0x23806a0u && BBK_GUI_HISTORY_ADDR(previous_buttons)==0x23806a4u,"saved page count");
_Static_assert(BBK_GUI_HISTORY_ADDR(cached)==0x23806acu && BBK_GUI_HISTORY_ADDR(key_flags)==0x23806c8u,"input event");
#define BBK_SCREEN_WIDTH_ADDR (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,display.screen.width))
#define BBK_SCREEN_HEIGHT_ADDR (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,display.screen.height))
_Static_assert(sizeof(struct BbkDesktopStartup)==224,"desktop initialization");
_Static_assert(BBK_SCREEN_WIDTH_ADDR==0x23806d4u && sizeof(native_gui_screen_width)==4,"display width");
_Static_assert(BBK_SCREEN_HEIGHT_ADDR==0x23806d8u && sizeof(native_gui_screen_height)==4,"display height");
_Static_assert(__builtin_offsetof(struct BbkDesktopStartup,ime_setup)==124,"IME start");
_Static_assert(__builtin_offsetof(struct BbkDesktopStartup,ime.pen_masks)==140,"IME map");
_Static_assert(__builtin_offsetof(struct BbkDesktopStartup,ime.pen_status)==204,"IME state");

/* The device stores four 2-bit LCD pixels per byte. A dictionary snapshot
 * covers the first 220 portrait rows, while page transfers use all 240. */
enum {
    BBK_LCD_COLUMNS=160, BBK_LCD_ROWS=240, BBK_LCD_PIXELS_PER_BYTE=4,
    BBK_LCD_PITCH=BBK_LCD_COLUMNS/BBK_LCD_PIXELS_PER_BYTE,
    BBK_LCD_PAGE_BYTES=BBK_LCD_PITCH*BBK_LCD_ROWS,
    BBK_LCD_PAGE_REMAINDER=BBK_LCD_PAGE_BYTES-sizeof(unsigned),
    BBK_LCD_DICTIONARY_BYTES=220*BBK_LCD_PITCH
};
_Static_assert(BBK_LCD_PAGE_BYTES==9600 && BBK_LCD_DICTIONARY_BYTES==8800,"LCD copy extent");
struct BbkFramebufferSlots {
    volatile unsigned char *front, *shadow;
};
extern volatile unsigned char *volatile native_gui_fb_front_pixels, *volatile native_gui_fb_shadow_pixels;
extern volatile unsigned native_gui_fb_shadow_enabled, native_gui_display_backend_active;
#define BBK_LCD_FRONT_ADDR (0x2268098u+__builtin_offsetof(struct BbkFramebufferSlots,front))
#define BBK_LCD_SHADOW_ADDR (0x2268098u+__builtin_offsetof(struct BbkFramebufferSlots,shadow))
#define BBK_LCD_SHADOW_ENABLED_ADDR 0x22932ecu
#define BBK_LCD_MODE_ADDR (BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,display.mode))
_Static_assert(BBK_LCD_SHADOW_ADDR==0x226809cu && sizeof(struct BbkFramebufferSlots)==8,"LCD pointers");
_Static_assert(BBK_LCD_MODE_ADDR==0x23806d0u && sizeof(struct BbkDisplayState)==12,"LCD mode and dimensions");
#endif
