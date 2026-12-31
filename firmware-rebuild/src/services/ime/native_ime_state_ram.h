/* SPDX-License-Identifier: Apache-2.0
 * Factory IME records. The desktop image initializes the pen masks and
 * window fields. The other ranges have no load image. Retain byte,
 * halfword and word views at the original GUI/handwriting interfaces.
 */
#ifndef NATIVE_IME_STATE_RAM_H
#define NATIVE_IME_STATE_RAM_H
#include "native_boot_io.h"
struct BbkImeStartup {
    int pen_masks[16],pen_status;
    unsigned list,selector,window;
    unsigned char length,selector_visible,initialized,reserved;
};
struct BbkImeSelector {
    unsigned char selected,reserved1[3];
    unsigned modes[9];
    unsigned char count,reserved41[3];
    int client[4],screen_x,screen_y;
    unsigned short key_x,key_y,pointer_x,pointer_y;
};
struct BbkImeRecognition {
    unsigned available;
    unsigned char choice,mask,accept_key,reserved7;
    unsigned key_gate,owner,control;
    unsigned char characters[20];
    unsigned match;
};
struct BbkImeMode {
    unsigned mode,filter;
    unsigned char page,count,alternate,reserved11;
    unsigned short selection;
    unsigned char code,layout;
};
struct BbkImePaint { unsigned char redraw,action; };
struct BbkImeWindow {
    unsigned construction;
    unsigned char lowercase,reserved5,selector_pending,reserved7;
    unsigned area,mouse_hook;
};
extern volatile struct BbkImeStartup native_ime_startup;
extern volatile struct BbkImeSelector native_ime_selector;
extern volatile unsigned char native_ime_capture;
extern volatile struct BbkImeRecognition native_ime_recognition;
extern volatile unsigned short native_ime_candidates[11],native_ime_strokes[6];
extern volatile unsigned char native_ime_code[7];
extern volatile struct BbkImeMode native_ime_mode;
extern volatile struct BbkImePaint native_ime_paint;
extern volatile struct BbkImeWindow native_ime_window;

#define IME_BOOT_ADDR(m) (BBK_INITIAL_RAM+0x6f0u+__builtin_offsetof(struct BbkImeStartup,m))
#define IME_SELECTOR_ADDR(m) (0x22a419cu+__builtin_offsetof(struct BbkImeSelector,m))
#define IME_CAPTURE_ADDR 0x22a4208u
#define IME_RECOGNITION_ADDR(m) (0x22a420cu+__builtin_offsetof(struct BbkImeRecognition,m))
#define IME_CANDIDATES_ADDR 0x22a4238u
#define IME_STROKES_ADDR 0x22a4250u
#define IME_CODE_ADDR 0x22a425cu
#define IME_MODE_ADDR(m) (0x22a4264u+__builtin_offsetof(struct BbkImeMode,m))
#define IME_PAINT_ADDR(m) (0x22a4274u+__builtin_offsetof(struct BbkImePaint,m))
#define IME_WINDOW_ADDR(m) (0x22a427cu+__builtin_offsetof(struct BbkImeWindow,m))
/* The selector originally clears only the first nine bytes of its
 * 36-byte mode array. Do not widen that write to the full table. */
enum { BBK_IME_SELECTOR_CLEAR=9 };

_Static_assert(IME_SELECTOR_ADDR(selected)==0x22a419cu,"IME_SELECTOR_ADDR(selected)");
_Static_assert(IME_SELECTOR_ADDR(modes)==0x22a41a0u,"IME_SELECTOR_ADDR(modes)");
_Static_assert(IME_SELECTOR_ADDR(count)==0x22a41c4u,"IME_SELECTOR_ADDR(count)");
_Static_assert(IME_SELECTOR_ADDR(client)==0x22a41c8u,"IME_SELECTOR_ADDR(client)");
_Static_assert(IME_SELECTOR_ADDR(screen_x)==0x22a41d8u,"IME_SELECTOR_ADDR(screen_x)");
_Static_assert(IME_SELECTOR_ADDR(screen_y)==0x22a41dcu,"IME_SELECTOR_ADDR(screen_y)");
_Static_assert(IME_SELECTOR_ADDR(key_x)==0x22a41e0u,"IME_SELECTOR_ADDR(key_x)");
_Static_assert(IME_SELECTOR_ADDR(key_y)==0x22a41e2u,"IME_SELECTOR_ADDR(key_y)");
_Static_assert(IME_SELECTOR_ADDR(pointer_x)==0x22a41e4u,"IME_SELECTOR_ADDR(pointer_x)");
_Static_assert(IME_SELECTOR_ADDR(pointer_y)==0x22a41e6u,"IME_SELECTOR_ADDR(pointer_y)");
_Static_assert(IME_CAPTURE_ADDR==0x22a4208u,"IME_CAPTURE_ADDR");
_Static_assert(IME_RECOGNITION_ADDR(available)==0x22a420cu,"IME_RECOGNITION_ADDR(available)");
_Static_assert(IME_RECOGNITION_ADDR(choice)==0x22a4210u,"IME_RECOGNITION_ADDR(choice)");
_Static_assert(IME_RECOGNITION_ADDR(mask)==0x22a4211u,"IME_RECOGNITION_ADDR(mask)");
_Static_assert(IME_RECOGNITION_ADDR(accept_key)==0x22a4212u,"IME_RECOGNITION_ADDR(accept_key)");
_Static_assert(IME_RECOGNITION_ADDR(key_gate)==0x22a4214u,"IME_RECOGNITION_ADDR(key_gate)");
_Static_assert(IME_RECOGNITION_ADDR(owner)==0x22a4218u,"IME_RECOGNITION_ADDR(owner)");
_Static_assert(IME_RECOGNITION_ADDR(control)==0x22a421cu,"IME_RECOGNITION_ADDR(control)");
_Static_assert(IME_RECOGNITION_ADDR(characters)==0x22a4220u,"IME_RECOGNITION_ADDR(characters)");
_Static_assert(IME_RECOGNITION_ADDR(match)==0x22a4234u,"IME_RECOGNITION_ADDR(match)");
_Static_assert(IME_CANDIDATES_ADDR==0x22a4238u,"IME_CANDIDATES_ADDR");
_Static_assert(IME_STROKES_ADDR==0x22a4250u,"IME_STROKES_ADDR");
_Static_assert(IME_CODE_ADDR==0x22a425cu,"IME_CODE_ADDR");
_Static_assert(IME_MODE_ADDR(mode)==0x22a4264u,"IME_MODE_ADDR(mode)");
_Static_assert(IME_MODE_ADDR(filter)==0x22a4268u,"IME_MODE_ADDR(filter)");
_Static_assert(IME_MODE_ADDR(page)==0x22a426cu,"IME_MODE_ADDR(page)");
_Static_assert(IME_MODE_ADDR(count)==0x22a426du,"IME_MODE_ADDR(count)");
_Static_assert(IME_MODE_ADDR(alternate)==0x22a426eu,"IME_MODE_ADDR(alternate)");
_Static_assert(IME_MODE_ADDR(selection)==0x22a4270u,"IME_MODE_ADDR(selection)");
_Static_assert(IME_MODE_ADDR(code)==0x22a4272u,"IME_MODE_ADDR(code)");
_Static_assert(IME_MODE_ADDR(layout)==0x22a4273u,"IME_MODE_ADDR(layout)");
_Static_assert(IME_PAINT_ADDR(redraw)==0x22a4274u,"IME_PAINT_ADDR(redraw)");
_Static_assert(IME_PAINT_ADDR(action)==0x22a4275u,"IME_PAINT_ADDR(action)");
_Static_assert(IME_WINDOW_ADDR(construction)==0x22a427cu,"IME_WINDOW_ADDR(construction)");
_Static_assert(IME_WINDOW_ADDR(lowercase)==0x22a4280u,"IME_WINDOW_ADDR(lowercase)");
_Static_assert(IME_WINDOW_ADDR(selector_pending)==0x22a4282u,"IME_WINDOW_ADDR(selector_pending)");
_Static_assert(IME_WINDOW_ADDR(area)==0x22a4284u,"IME_WINDOW_ADDR(area)");
_Static_assert(IME_WINDOW_ADDR(mouse_hook)==0x22a4288u,"IME_WINDOW_ADDR(mouse_hook)");
_Static_assert(IME_BOOT_ADDR(pen_masks)==0x23806f0u,"IME_BOOT_ADDR(pen_masks)");
_Static_assert(IME_BOOT_ADDR(pen_status)==0x2380730u,"IME_BOOT_ADDR(pen_status)");
_Static_assert(IME_BOOT_ADDR(list)==0x2380734u,"IME_BOOT_ADDR(list)");
_Static_assert(IME_BOOT_ADDR(selector)==0x2380738u,"IME_BOOT_ADDR(selector)");
_Static_assert(IME_BOOT_ADDR(window)==0x238073cu,"IME_BOOT_ADDR(window)");
_Static_assert(IME_BOOT_ADDR(length)==0x2380740u,"IME_BOOT_ADDR(length)");
_Static_assert(IME_BOOT_ADDR(selector_visible)==0x2380741u,"IME_BOOT_ADDR(selector_visible)");
_Static_assert(IME_BOOT_ADDR(initialized)==0x2380742u,"IME_BOOT_ADDR(initialized)");
#endif
