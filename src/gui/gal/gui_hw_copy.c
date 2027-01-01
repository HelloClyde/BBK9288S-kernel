/* SPDX-License-Identifier: Apache-2.0
 * Synchronous original DMA-byte submission. CPU IE instructions remain in
 * the separately recovered native_usb_ie_clear/set CPU-only providers.
 * Clearing IE then unconditionally setting it is the original contract.
 */
#include "native_power_registers.h"
#include "native_gui_packed_rows.h"
void native_usb_ie_clear(void);
void native_usb_ie_set(void);
typedef struct {u32 count,source,destination,control;} CopyDMA;
_Static_assert(sizeof(CopyDMA)==16&&__builtin_offsetof(CopyDMA,control)==12,"DMA register layout");
FN(native_gui_hw_CopyBytes)
void native_gui_hw_CopyBytes(const volatile u8 *source,volatile u8 *destination,unsigned count,unsigned flags)
{
    volatile CopyDMA *dma=(volatile CopyDMA*)C33_COPY_DMA_BASE;
    native_usb_ie_clear();
    dma->count=count|0x80000000u;
    dma->source=(u32)source|(flags&0xb0000000u);
    dma->destination=(u32)destination|(flags<<4);
    volatile u8 *active=(volatile u8*)&dma->control;
    *active=(u8)(*active|1u);
    C33_INTERRUPT.route[10]=2;
    while(*active&1u){}
    native_usb_ie_set();
}
