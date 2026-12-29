/* SPDX-License-Identifier: Apache-2.0
 * The same status fields are read by the launcher, UI timers and power
 * manager. Preserve the exact word, halfword and byte bus transactions.
 */
#ifndef NATIVE_POWER_DISPLAY_RAM_H
#define NATIVE_POWER_DISPLAY_RAM_H
struct NativePowerWaitFlags {
    unsigned char repeat_armed, modal_active;
};
struct NativeStatusPowerDisplay {
    unsigned battery_image;
    unsigned usb_image_active;
    unsigned blink_enabled;
    unsigned shell_mode;
    unsigned start_hook_registered;
};
struct NativeStatusLighting {
    unsigned mouse_hook;
    unsigned pending;
    union { unsigned word; unsigned char low; } backlight;
};
extern volatile struct NativePowerWaitFlags native_power_wait_flags;
extern volatile struct NativeStatusPowerDisplay native_status_power_display;
extern volatile struct NativeStatusLighting native_status_lighting;
extern volatile short native_status_usb_panel_open, native_status_alt_display;
#include "native_shell_windows.h"
/* Startup initialization and the media sequence generator share this word. */
extern volatile unsigned native_runtime_initialized;
#define PWR_DISPLAY (*(__typeof__(native_status_power_display) *)0x2380774u)
#define PWR_LIGHT (*(__typeof__(native_status_lighting) *)0x2380760u)
#define PWR_USB_OPEN (*(__typeof__(native_status_usb_panel_open) *)0x238078au)
#define PWR_ALT_DISPLAY (*(__typeof__(native_status_alt_display) *)0x238078cu)
#define PWR_WINDOW BBK_STATUS_WINDOW
_Static_assert(sizeof(struct NativePowerWaitFlags)==2 && __builtin_offsetof(struct NativePowerWaitFlags,modal_active)==1,"modal input flags");
_Static_assert(sizeof(struct NativeStatusPowerDisplay)==20 &&
               __builtin_offsetof(struct NativeStatusPowerDisplay,usb_image_active)==4 &&
               __builtin_offsetof(struct NativeStatusPowerDisplay,blink_enabled)==8 &&
               __builtin_offsetof(struct NativeStatusPowerDisplay,shell_mode)==12 &&
               __builtin_offsetof(struct NativeStatusPowerDisplay,start_hook_registered)==16,"status power ABI");
_Static_assert(sizeof(struct NativeStatusLighting)==12 &&
               __builtin_offsetof(struct NativeStatusLighting,pending)==4 &&
               __builtin_offsetof(struct NativeStatusLighting,backlight)==8,"lighting ABI");
_Static_assert(sizeof(native_status_usb_panel_open)==2 && sizeof(native_status_alt_display)==2,"panel flags");
#endif
