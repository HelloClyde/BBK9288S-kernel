/* SPDX-License-Identifier: Apache-2.0
 * Physical key scan, long-press notification and tone timer. The six active-
 * low bits are carried unmodified until native_gui_event_ReadKeyCode.
 * Leave 0x22681ed..0x22681f3 and 0x22681f7 unowned. A word write to the
 * contact flag coexists with low-byte reads on the original little-endian CPU.
 */
#ifndef NATIVE_KEY_SCAN_RAM_H
#define NATIVE_KEY_SCAN_RAM_H
struct NativeKeyHold {
    unsigned short ticks;
    unsigned char combined, audio_pending;
};
struct NativeInputActivity {
    unsigned contact, key_down;
};
extern volatile unsigned char native_key_scan_code;
extern volatile unsigned char native_key_scan_started;
extern volatile unsigned char native_key_scan_sample;
extern volatile unsigned char native_key_scan_stable;
extern volatile struct NativeKeyHold native_key_hold;
extern volatile unsigned native_key_tone_ticks;
extern volatile struct NativeInputActivity native_input_activity;

#define BBK_KEY_CODE_ADDR 0x22681ecu
#define BBK_KEY_STARTED_ADDR 0x22681f4u
#define BBK_KEY_SAMPLE_ADDR 0x22681f5u
#define BBK_KEY_STABLE_ADDR 0x22681f6u
#define BBK_KEY_HOLD_ADDR(m) (0x22681f8u+__builtin_offsetof(struct NativeKeyHold,m))
#define BBK_KEY_TONE_TICKS_ADDR 0x22681fcu
#define BBK_ACTIVITY_ADDR(m) (0x2380068u+__builtin_offsetof(struct NativeInputActivity,m))
_Static_assert(sizeof(native_key_hold)==4 && BBK_KEY_HOLD_ADDR(combined)==0x22681fau,"key hold");
_Static_assert(BBK_KEY_HOLD_ADDR(audio_pending)==0x22681fbu,"audio pending");
_Static_assert(BBK_KEY_TONE_TICKS_ADDR+sizeof(native_key_tone_ticks)==0x2268200u,"tone counter");
_Static_assert(sizeof(native_input_activity)==8 && BBK_ACTIVITY_ADDR(key_down)==0x238006cu,"input activity");
#endif
