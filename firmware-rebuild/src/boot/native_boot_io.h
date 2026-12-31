/* SPDX-License-Identifier: Apache-2.0
 * Stock startup copy. Only the original C expressions perform writes.
 * Byte fields are volatile at each existing consumer. Coordinates and
 * counters retain native word/halfword widths and address arithmetic.
 */
#ifndef BBK_NATIVE_STARTUP_IO_H
#define BBK_NATIVE_STARTUP_IO_H
/* RTC minute interrupt and input IRQs share these byte pairs with
 * the GUI. A zero count expires on the next minute interrupt. The
 * periodic pending byte also carries the audio worker's notification. */
struct BoardCountdown { unsigned char remaining, pending; };
enum { BBK_PERIODIC_AUDIO_EVENT = 0x55 };
struct Board {
    unsigned char enabled;
    struct BoardCountdown periodic, auto_power, standby, backlight;
    unsigned char allow_power,alarm_match,reset_seen;
    unsigned char reserved12,suppress_rtc_irq,reserved14[2];
    int width,height,bits,planes;
};
struct PointerInput {
    int last_x,last_y;
    unsigned char key_state,key_tone,backlight,reserved11;
    unsigned short x,y;
    unsigned char threshold,adc9,phase,index;
    unsigned char sampling_mode;
    unsigned char reserved21[31];
};
struct StorageState {
    unsigned cwd_slots[4],initialized;
    unsigned short end_marker[16],bad_marker[16];
    unsigned logical_map,physical_map,scratch,attach_timeout;
    unsigned descriptor[4];
    unsigned char read_capacity,pad[3];
    unsigned playback_counter,lyric_loaded;
};
/* Writable target of the startup copy. No zeroing, duplicate image or
 * independent initializer is emitted for the in-memory view. */
extern volatile struct StorageState native_boot_ram_storage;
#define BBK_INITIAL_RAM 0x2380000u
#define BBK_BOARD_RAM BBK_INITIAL_RAM
#define BBK_POINTER_RAM (BBK_INITIAL_RAM+0xa8u)
#define BBK_STORAGE_RAM (BBK_INITIAL_RAM+0x11878u)
_Static_assert(sizeof(struct Board)==32,"startup board");
_Static_assert(sizeof(struct PointerInput)==52,"startup input");
_Static_assert(sizeof(struct StorageState)==128,"startup storage");
_Static_assert(__builtin_offsetof(struct StorageState,cwd_slots)==0x0 && sizeof(native_boot_ram_storage.cwd_slots)==16,"storage cwd_slots");
_Static_assert(__builtin_offsetof(struct StorageState,initialized)==0x10 && sizeof(native_boot_ram_storage.initialized)==4,"storage initialized");
_Static_assert(__builtin_offsetof(struct StorageState,end_marker)==0x14 && sizeof(native_boot_ram_storage.end_marker)==32,"storage end_marker");
_Static_assert(__builtin_offsetof(struct StorageState,bad_marker)==0x34 && sizeof(native_boot_ram_storage.bad_marker)==32,"storage bad_marker");
_Static_assert(__builtin_offsetof(struct StorageState,logical_map)==0x54 && sizeof(native_boot_ram_storage.logical_map)==4,"storage logical_map");
_Static_assert(__builtin_offsetof(struct StorageState,physical_map)==0x58 && sizeof(native_boot_ram_storage.physical_map)==4,"storage physical_map");
_Static_assert(__builtin_offsetof(struct StorageState,scratch)==0x5c && sizeof(native_boot_ram_storage.scratch)==4,"storage scratch");
_Static_assert(__builtin_offsetof(struct StorageState,attach_timeout)==0x60 && sizeof(native_boot_ram_storage.attach_timeout)==4,"storage attach_timeout");
_Static_assert(__builtin_offsetof(struct StorageState,descriptor)==0x64 && sizeof(native_boot_ram_storage.descriptor)==16,"storage descriptor");
_Static_assert(__builtin_offsetof(struct StorageState,read_capacity)==0x74 && sizeof(native_boot_ram_storage.read_capacity)==1,"storage read_capacity");
_Static_assert(__builtin_offsetof(struct StorageState,playback_counter)==0x78 && sizeof(native_boot_ram_storage.playback_counter)==4,"storage playback_counter");
_Static_assert(__builtin_offsetof(struct StorageState,lyric_loaded)==0x7c && sizeof(native_boot_ram_storage.lyric_loaded)==4,"storage lyric_loaded");
_Static_assert(BBK_STORAGE_RAM+sizeof(struct StorageState)==0x23918f8u,"end storage");
#define BBK_IO_BOARD_ENABLED (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,enabled))
_Static_assert(BBK_IO_BOARD_ENABLED==0x2380000u,"Board.enabled");
#define BBK_BOARD_AT (*(volatile struct Board *)BBK_BOARD_RAM)
_Static_assert(sizeof(struct BoardCountdown)==2,"RTC counter and event");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,periodic.remaining)==0x2380001u,"Board.periodic.remaining");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,periodic.pending)==0x2380002u,"Board.periodic.pending");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,auto_power.remaining)==0x2380003u,"Board.auto_power.remaining");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,auto_power.pending)==0x2380004u,"Board.auto_power.pending");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,standby.remaining)==0x2380005u,"Board.standby.remaining");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,standby.pending)==0x2380006u,"Board.standby.pending");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,backlight.remaining)==0x2380007u,"Board.backlight.remaining");
_Static_assert(BBK_BOARD_RAM+__builtin_offsetof(struct Board,backlight.pending)==0x2380008u,"Board.backlight.pending");
#define BBK_IO_BOARD_ALLOW_POWER (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,allow_power))
_Static_assert(BBK_IO_BOARD_ALLOW_POWER==0x2380009u,"Board.allow_power");
#define BBK_IO_BOARD_ALARM_MATCH (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,alarm_match))
_Static_assert(BBK_IO_BOARD_ALARM_MATCH==0x238000au,"Board.alarm_match");
#define BBK_IO_BOARD_RESET_SEEN (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,reset_seen))
_Static_assert(BBK_IO_BOARD_RESET_SEEN==0x238000bu,"Board.reset_seen");
#define BBK_IO_BOARD_SUPPRESS_RTC_IRQ (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,suppress_rtc_irq))
_Static_assert(BBK_IO_BOARD_SUPPRESS_RTC_IRQ==0x238000du,"Board.suppress_rtc_irq");
#define BBK_IO_BOARD_WIDTH (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,width))
_Static_assert(BBK_IO_BOARD_WIDTH==0x2380010u,"Board.width");
#define BBK_IO_BOARD_HEIGHT (BBK_BOARD_RAM+(unsigned)__builtin_offsetof(struct Board,height))
_Static_assert(BBK_IO_BOARD_HEIGHT==0x2380014u,"Board.height");
#define BBK_IO_POINTER_LAST_X (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,last_x))
_Static_assert(BBK_IO_POINTER_LAST_X==0x23800a8u,"PointerInput.last_x");
#define BBK_IO_POINTER_LAST_Y (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,last_y))
_Static_assert(BBK_IO_POINTER_LAST_Y==0x23800acu,"PointerInput.last_y");
#define BBK_IO_POINTER_KEY_STATE (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,key_state))
_Static_assert(BBK_IO_POINTER_KEY_STATE==0x23800b0u,"PointerInput.key_state");
#define BBK_IO_POINTER_KEY_TONE (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,key_tone))
_Static_assert(BBK_IO_POINTER_KEY_TONE==0x23800b1u,"PointerInput.key_tone");
#define BBK_IO_POINTER_BACKLIGHT (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,backlight))
_Static_assert(BBK_IO_POINTER_BACKLIGHT==0x23800b2u,"PointerInput.backlight");
#define BBK_IO_POINTER_X (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,x))
_Static_assert(BBK_IO_POINTER_X==0x23800b4u,"PointerInput.x");
#define BBK_IO_POINTER_Y (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,y))
_Static_assert(BBK_IO_POINTER_Y==0x23800b6u,"PointerInput.y");
#define BBK_IO_POINTER_THRESHOLD (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,threshold))
_Static_assert(BBK_IO_POINTER_THRESHOLD==0x23800b8u,"PointerInput.threshold");
#define BBK_IO_POINTER_ADC9 (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,adc9))
_Static_assert(BBK_IO_POINTER_ADC9==0x23800b9u,"PointerInput.adc9");
#define BBK_IO_POINTER_PHASE (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,phase))
_Static_assert(BBK_IO_POINTER_PHASE==0x23800bau,"PointerInput.phase");
#define BBK_IO_POINTER_INDEX (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,index))
_Static_assert(BBK_IO_POINTER_INDEX==0x23800bbu,"PointerInput.index");
#define BBK_IO_POINTER_SAMPLING_MODE (BBK_POINTER_RAM+(unsigned)__builtin_offsetof(struct PointerInput,sampling_mode))
_Static_assert(BBK_IO_POINTER_SAMPLING_MODE==0x23800bcu,"PointerInput.sampling_mode");
#define BBK_IO_STORAGE_LOGICAL_MAP (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,logical_map))
_Static_assert(BBK_IO_STORAGE_LOGICAL_MAP==0x23918ccu,"StorageState.logical_map");
#define BBK_IO_STORAGE_PHYSICAL_MAP (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,physical_map))
_Static_assert(BBK_IO_STORAGE_PHYSICAL_MAP==0x23918d0u,"StorageState.physical_map");
#define BBK_IO_STORAGE_SCRATCH (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,scratch))
_Static_assert(BBK_IO_STORAGE_SCRATCH==0x23918d4u,"StorageState.scratch");
#define BBK_IO_STORAGE_READ_CAPACITY (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,read_capacity))
_Static_assert(BBK_IO_STORAGE_READ_CAPACITY==0x23918ecu,"StorageState.read_capacity");
#define BBK_IO_STORAGE_PLAYBACK_COUNTER (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,playback_counter))
_Static_assert(BBK_IO_STORAGE_PLAYBACK_COUNTER==0x23918f0u,"StorageState.playback_counter");
#define BBK_IO_STORAGE_LYRIC_LOADED (BBK_STORAGE_RAM+(unsigned)__builtin_offsetof(struct StorageState,lyric_loaded))
_Static_assert(BBK_IO_STORAGE_LYRIC_LOADED==0x23918f4u,"StorageState.lyric_loaded");
#endif
