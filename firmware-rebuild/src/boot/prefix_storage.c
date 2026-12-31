/* Fixed reserved vector words and SDK directory roots. The address arrays
 * are emitted by the existing typed API registry, including aliases. */
#include <stddef.h>
#define SLOT(name) __attribute__((used,section(".fixed_" #name),aligned(4)))
typedef unsigned Word;
_Static_assert(sizeof(Word)==4,"vector width");
_Static_assert(sizeof(Word *)==sizeof(Word),"S1C33 pointers");
#define NONE3 {0,0,0}
SLOT(reserved01) const Word native_prefix_reserved01[3]=NONE3;
SLOT(reserved05) const Word native_prefix_reserved05[1]={0};
SLOT(reserved09) const Word native_prefix_reserved09[3]=NONE3;
SLOT(reserved27) const Word native_prefix_reserved27[3]=NONE3;
SLOT(reserved36) const Word native_prefix_reserved36[2]={0,0};
SLOT(reserved40) const Word native_prefix_reserved40[2]={0,0};
SLOT(reserved48) const Word native_prefix_reserved48[2]={0,0};

#define INVALID (~0u)
SLOT(reserved115) const Word native_prefix_reserved115[13]={
    INVALID,INVALID,INVALID,INVALID,INVALID,INVALID,INVALID,
    INVALID,INVALID,INVALID,INVALID,INVALID,INVALID
};

#include "native_bda_audio.h"
#include "native_bda_dictionary.h"

SLOT(audio_root)
const struct audio_api *const native_prefix_audio_root=&native_prefix_audio_words;

struct DictionaryRoot {
    const struct dictionary_api *table;
    Word reserved;
};
_Static_assert(offsetof(struct DictionaryRoot,reserved)==4,"last directory word");
_Static_assert(sizeof(struct DictionaryRoot)==8,"dictionary descriptor");

SLOT(dictionary_root)
const struct DictionaryRoot native_prefix_dictionary_root={
    &native_prefix_dictionary_words,0
};

SLOT(dictionary_reserved)
const Word native_prefix_dictionary_reserved[11]={0};

/* Register-frame entry addresses. These slots are consumed by hardware,
 * never called through the ordinary C ABI. Keep the reset linker alias. */
typedef void (*NativeVector)(void);
_Static_assert(sizeof(NativeVector)==4,"hardware vector width");
extern void native_reset(void);
extern void native_audio_DeviceIRQ(void);
extern void native_audio_PlaybackTimerIRQ(void);
extern void native_fault_BusErrorEntry(void);
extern void native_fault_DefaultEntry(void);
extern void native_fault_DivZeroEntry(void);
extern void native_input_TouchTimerIRQ(void);
extern void native_input_irq70(void);
extern void native_rtc_MinuteIRQ(void);
extern void native_timer_ClockIRQ(void);
extern void native_timer_KeyScanIRQ(void);
extern void native_timer_KeyToneIRQ(void);
extern void native_timer_KeyWakeIRQ(void);
extern void native_timer_TickIRQ(void);
extern void native_uart_ErrorIRQ(void);
extern void native_uart_ReceiveIRQ(void);
extern void native_uart_TransmitIRQ(void);
extern void native_usb_dma_irq(void);
extern void native_usb_irq(void);

#define VECTOR_SECTION(s) __attribute__((used,section(s),aligned(4)))
VECTOR_SECTION(".native_prefix")
NativeVector const native_vector_reset=native_reset;

VECTOR_SECTION(".prefix_live_1")
NativeVector const native_vector_block_1[1]={
    [0]=native_fault_DivZeroEntry,
};

VECTOR_SECTION(".prefix_live_2")
NativeVector const native_vector_block_2[3]={
    [0]=native_fault_BusErrorEntry,
    [1]=native_fault_DefaultEntry,
    [2]=native_fault_DefaultEntry,
};

VECTOR_SECTION(".prefix_live_3")
NativeVector const native_vector_block_3[15]={
    [0]=native_fault_DefaultEntry,
    [1]=native_fault_DefaultEntry,
    [2]=native_fault_DefaultEntry,
    [3]=native_fault_DefaultEntry,
    [4]=native_fault_DefaultEntry,
    [5]=native_fault_DefaultEntry,
    [6]=native_fault_DefaultEntry,
    [7]=native_audio_DeviceIRQ,
    [8]=native_timer_KeyWakeIRQ,
    [9]=native_fault_DefaultEntry,
    [10]=native_fault_DefaultEntry,
    [11]=native_fault_DefaultEntry,
    [12]=native_fault_DefaultEntry,
    [13]=native_usb_dma_irq,
    [14]=native_fault_DefaultEntry,
};

VECTOR_SECTION(".prefix_live_4")
NativeVector const native_vector_block_4[6]={
    [0]=native_timer_KeyToneIRQ,
    [1]=native_fault_DefaultEntry,
    [2]=native_fault_DefaultEntry,
    [3]=native_fault_DefaultEntry,
    [4]=native_fault_DefaultEntry,
    [5]=native_fault_DefaultEntry,
};

VECTOR_SECTION(".prefix_live_5")
NativeVector const native_vector_block_5[2]={
    [0]=native_timer_ClockIRQ,
    [1]=native_fault_DefaultEntry,
};

VECTOR_SECTION(".prefix_live_6")
NativeVector const native_vector_block_6[6]={
    [0]=native_input_TouchTimerIRQ,
    [1]=native_fault_DefaultEntry,
    [2]=native_fault_DefaultEntry,
    [3]=native_fault_DefaultEntry,
    [4]=native_audio_PlaybackTimerIRQ,
    [5]=native_fault_DefaultEntry,
};

VECTOR_SECTION(".prefix_live_7")
NativeVector const native_vector_block_7[65]={
    [0]=native_timer_TickIRQ,
    [1]=native_fault_DefaultEntry,
    [2]=native_fault_DefaultEntry,
    [3]=native_timer_KeyScanIRQ,
    [4]=native_fault_DefaultEntry,
    [5]=native_fault_DefaultEntry,
    [6]=native_uart_ErrorIRQ,
    [7]=native_uart_ReceiveIRQ,
    [8]=native_uart_TransmitIRQ,
    [9]=native_fault_DefaultEntry,
    [10]=native_fault_DefaultEntry,
    [11]=native_fault_DefaultEntry,
    [12]=native_fault_DefaultEntry,
    [13]=native_fault_DefaultEntry,
    [14]=native_fault_DefaultEntry,
    [15]=native_rtc_MinuteIRQ,
    [16]=native_fault_DefaultEntry,
    [17]=native_fault_DefaultEntry,
    [18]=native_timer_KeyWakeIRQ,
    [19]=native_timer_KeyWakeIRQ,
    [20]=native_input_irq70,
    [21]=native_fault_DefaultEntry,
    [22]=native_fault_DefaultEntry,
    [23]=native_fault_DefaultEntry,
    [24]=native_fault_DefaultEntry,
    [25]=native_fault_DefaultEntry,
    [26]=native_fault_DefaultEntry,
    [27]=native_fault_DefaultEntry,
    [28]=native_fault_DefaultEntry,
    [29]=native_fault_DefaultEntry,
    [30]=native_fault_DefaultEntry,
    [31]=native_fault_DefaultEntry,
    [32]=native_fault_DefaultEntry,
    [33]=native_fault_DefaultEntry,
    [34]=native_fault_DefaultEntry,
    [35]=native_fault_DefaultEntry,
    [36]=native_fault_DefaultEntry,
    [37]=native_fault_DefaultEntry,
    [38]=native_fault_DefaultEntry,
    [39]=native_fault_DefaultEntry,
    [40]=native_usb_irq,
    [41]=native_fault_DefaultEntry,
    [42]=native_fault_DefaultEntry,
    [43]=native_fault_DefaultEntry,
    [44]=native_fault_DefaultEntry,
    [45]=native_fault_DefaultEntry,
    [46]=native_fault_DefaultEntry,
    [47]=native_fault_DefaultEntry,
    [48]=native_fault_DefaultEntry,
    [49]=native_fault_DefaultEntry,
    [50]=native_fault_DefaultEntry,
    [51]=native_fault_DefaultEntry,
    [52]=native_fault_DefaultEntry,
    [53]=native_fault_DefaultEntry,
    [54]=native_fault_DefaultEntry,
    [55]=native_fault_DefaultEntry,
    [56]=native_fault_DefaultEntry,
    [57]=native_fault_DefaultEntry,
    [58]=native_fault_DefaultEntry,
    [59]=native_fault_DefaultEntry,
    [60]=native_fault_DefaultEntry,
    [61]=native_fault_DefaultEntry,
    [62]=native_fault_DefaultEntry,
    [63]=native_fault_DefaultEntry,
    [64]=native_fault_DefaultEntry,
};

/* The SDK dispatch arrays consist of generic entry addresses, exactly as
 * declared by the registry generator. The runtime table has a separate type. */
typedef void (*NativeAPIAddress)(void);
extern NativeAPIAddress const native_api_ros[57];
extern NativeAPIAddress const native_api_gui[470];
extern NativeAPIAddress const native_api_fs[30];
struct native_runtime_api;
extern const struct native_runtime_api native_runtime_table;
VECTOR_SECTION(".prefix_live_8")
NativeAPIAddress const *const native_vector_api_roots[3]={
    native_api_ros,native_api_gui,native_api_fs
};
VECTOR_SECTION(".prefix_live_9")
const struct native_runtime_api *const native_vector_runtime_root=&native_runtime_table;
_Static_assert(sizeof(native_vector_api_roots)==12 && sizeof(native_vector_runtime_root)==4,"API directory");
