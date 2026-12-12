/* SPDX-License-Identifier: Apache-2.0
 * C recovery of the pinned original protocol entry points. Preserve original
 * behaviour here; Debug/V600/LUN1 changes belong in a later migration.
 */
#include "native_subsystems.h"
extern volatile native_u8 native_usb_setup_bytes[];
extern volatile native_u8 native_usb_configuration,native_usb_interface;
extern volatile native_u8 native_usb_control_reply;
extern volatile native_u16 native_usb_control_remaining,native_usb_control_count;
extern volatile native_addr32 native_usb_control_pointer;
extern volatile native_u8 native_usb_cbw_bytes[],native_usb_cdb_bytes[];
extern volatile native_u8 native_usb_direction_state,native_usb_command_flags;
extern volatile native_u32 native_usb_host_transfer_bytes;
extern volatile native_u8 native_usb_ep_in_state,native_usb_ep_out_state,native_usb_bot_state;
extern volatile native_u8 native_usb_stall_register;

__attribute__((section(".c_native_usb_get_max_lun")))
unsigned native_usb_get_max_lun(void)
{
    if (!(native_usb_setup_bytes[0]&0x80) || (native_usb_setup_bytes[0]&31)!=1 ||
        native_usb_configuration!=2 || native_usb_setup_bytes[3]!=0 ||
        native_usb_setup_bytes[2]!=0 || native_usb_setup_bytes[5]!=0 ||
        native_usb_setup_bytes[7]!=0 || native_usb_setup_bytes[6]!=1 ||
        native_usb_setup_bytes[4]!=0 || native_usb_interface!=0)
        return 1;
    native_usb_control_reply=0;
    native_usb_control_count=1;
    native_usb_control_remaining=1;
    native_usb_control_pointer=(native_addr32)&native_usb_control_reply;
    return 0;
}

__attribute__((section(".c_native_usb_decode_cbw")))
unsigned native_usb_decode_cbw(void)
{
    if (native_usb_cbw_bytes[0]!=0x55 || native_usb_cbw_bytes[1]!=0x53 ||
        native_usb_cbw_bytes[2]!=0x42 || native_usb_cbw_bytes[3]!=0x43)
        goto stall;
    native_usb_host_transfer_bytes=((native_u32)native_usb_cbw_bytes[11]<<24)|
        ((native_u32)native_usb_cbw_bytes[10]<<16)|
        ((native_u32)native_usb_cbw_bytes[9]<<8)|native_usb_cbw_bytes[8];
    if(native_usb_cbw_bytes[12]&0x80)native_usb_direction_state|=0x40;
    else native_usb_direction_state&=0xbf;
    if(native_usb_cbw_bytes[13]!=0)goto stall;
    /* The original copies the raw length byte, including values >16. This
     * recovery intentionally preserves that quirk for differential testing. */
    unsigned n=native_usb_cbw_bytes[14];
    volatile native_u8 *last=0;
    for(unsigned i=0;i<n;++i){
        last=&native_usb_cdb_bytes[i];
        *last=native_usb_cbw_bytes[15+i];
    }
    native_usb_command_flags|=1;
    /* Preserve the native R4 result as well, even though the driver treats
     * this callback as void: zero-length gives 0, else the last output byte. */
    return (native_addr32)last;
stall:
    native_usb_stall_register|=0x40;
    native_usb_ep_in_state=3;
    native_usb_ep_out_state=3;
    native_usb_bot_state=3;
    return 3;
}
