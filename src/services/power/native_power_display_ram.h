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
/* Match the layout copied by startup. Use field offsets for accesses
 * that need the original fixed-base addressing and access order. */
#include "native_launcher_initial.h"
#define PWR_DISPLAY (*(__typeof__(native_status_power_display) *)BBK_LAUNCHER_FIELD(battery_image))
#define PWR_LIGHT (*(__typeof__(native_status_lighting) *)BBK_LAUNCHER_FIELD(mouse_hook))
#define PWR_USB_OPEN (*(__typeof__(native_status_usb_panel_open) *)BBK_LAUNCHER_FIELD(overlay_visible))
#define PWR_ALT_DISPLAY (*(__typeof__(native_status_alt_display) *)BBK_LAUNCHER_FIELD(show_clock))
_Static_assert(BBK_LAUNCHER_FIELD(battery_blink)==BBK_LAUNCHER_FIELD(battery_image)+
               __builtin_offsetof(struct NativeStatusPowerDisplay,blink_enabled),"status blink offset");
_Static_assert(BBK_LAUNCHER_FIELD(alternate_layout)==BBK_LAUNCHER_FIELD(battery_image)+
               __builtin_offsetof(struct NativeStatusPowerDisplay,shell_mode),"status mode offset");
_Static_assert(BBK_LAUNCHER_FIELD(backlight)==BBK_LAUNCHER_FIELD(mouse_hook)+
               __builtin_offsetof(struct NativeStatusLighting,backlight),"backlight offset");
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
