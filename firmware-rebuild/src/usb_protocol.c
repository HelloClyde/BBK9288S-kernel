/* SPDX-License-Identifier: Apache-2.0
 * C recovery of the pinned original protocol entry points. Preserve original
 * behaviour here; Debug/V600/LUN1 changes belong in a later migration.
 */
#include "native_usb_bot_flags.h"
#include "native_usb_setup.h"
#include "usb_transport_abi.h"
#include "native_mmio_ports.h"
/* Subobject views resolve against the two typed NOBITS owners in fixed_ram.py. */
/* These linker views retain the device layout's access widths and
 * independent address loads required by the fixed 158-byte reader. */
extern __typeof__(USB_DEVICE.control_remaining) native_usb_control_remaining;
extern __typeof__(USB_DEVICE.control_count) native_usb_control_count;
extern __typeof__(USB_DEVICE.control_pointer) native_usb_control_pointer;
_Static_assert(sizeof(USB_DEVICE.control_reply[0]) == 1 &&
               sizeof(USB_DEVICE.control_count) == 2 &&
               sizeof(USB_DEVICE.control_remaining) == 2 &&
               sizeof(USB_DEVICE.control_pointer) == 4, "control endpoint widths");
extern volatile native_u8 native_usb_cbw_bytes[],native_usb_cdb_bytes[];
extern volatile native_u8 native_usb_direction_state,native_usb_command_flags;
extern volatile native_u32 native_usb_host_transfer_bytes;
extern volatile native_u8 native_usb_ep_in_state,native_usb_ep_out_state,native_usb_bot_state;

__attribute__((section(".c_native_usb_get_max_lun")))
unsigned native_usb_get_max_lun(void)
{
    if (!(native_usb_ports.setup.request_type&USB_SETUP_IN) || (native_usb_ports.setup.request_type&USB_RECIPIENT_MASK)!=USB_TO_INTERFACE ||
        USB_DEVICE.configuration!=USB_CONFIGURED_STATE || native_usb_ports.setup.value_high!=0 ||
        native_usb_ports.setup.value_low!=0 || native_usb_ports.setup.index_high!=0 ||
        native_usb_ports.setup.length_high!=0 || native_usb_ports.setup.length_low!=1 ||
        native_usb_ports.setup.index_low!=0 || USB_DEVICE.interface_no!=USB_BOT_INTERFACE)
        return 1;
    USB_DEVICE.control_reply[0] = 0;
    native_usb_control_count=1;
    native_usb_control_remaining=1;
    native_usb_control_pointer=(native_addr32)&USB_DEVICE.control_reply[0];
    return 0;
}

/* Alias of the first CBW byte. Keep the unbounded byte-index expression
 * for the factory copy loop. A length greater than 16 must not become an
 * out-of-bounds C subscript of UsbCommandBlockBytes.command. */
#define CBW_BYTE(member) native_usb_cbw_bytes[offsetof(UsbCommandBlockBytes,member)]
_Static_assert(offsetof(UsbCommandBlockBytes,signature)==0 &&
               offsetof(UsbCommandBlockBytes,length)==8 &&
               offsetof(UsbCommandBlockBytes,flags)==12 &&
               offsetof(UsbCommandBlockBytes,lun)==13 &&
               offsetof(UsbCommandBlockBytes,command_length)==14 &&
               offsetof(UsbCommandBlockBytes,command)==15,"CBW byte fields");

__attribute__((section(".c_native_usb_decode_cbw")))
unsigned native_usb_decode_cbw(void)
{
    if (CBW_BYTE(signature[0])!=0x55 || CBW_BYTE(signature[1])!=0x53 ||
        CBW_BYTE(signature[2])!=0x42 || CBW_BYTE(signature[3])!=0x43)
        goto stall;
    native_usb_host_transfer_bytes=((native_u32)CBW_BYTE(length[3])<<24)|
        ((native_u32)CBW_BYTE(length[2])<<16)|
        ((native_u32)CBW_BYTE(length[1])<<8)|CBW_BYTE(length[0]);
    if(CBW_BYTE(flags)&USB_CBW_DIRECTION_IN)native_usb_direction_state|=USB_BOT_DATA_IN;
    else native_usb_direction_state&=USB_CLEAR_BITS8(USB_BOT_DATA_IN);
    if(CBW_BYTE(lun)!=0)goto stall;
    /* The original copies the raw length byte, including values >16. This
     * recovery intentionally preserves that quirk for differential testing. */
    unsigned n=CBW_BYTE(command_length);
    volatile native_u8 *last=0;
    for(unsigned i=0;i<n;++i){
        last=&native_usb_cdb_bytes[i];
        *last=native_usb_cbw_bytes[offsetof(UsbCommandBlockBytes,command)+i];
    }
    native_usb_command_flags|=USB_COMMAND_READY;
    /* Preserve the native R4 result as well, even though the driver treats
     * this callback as void: zero-length gives 0, else the last output byte. */
    return (native_addr32)last;
stall:
    native_usb_ports.sequence|=0x40;
    native_usb_ep_in_state=USB_PIPE_HALTED;
    native_usb_ep_out_state=USB_PIPE_HALTED;
    native_usb_bot_state=USB_COMMAND_RECOVERY;
    return 3;
}

_Static_assert(offsetof(UsbDeviceFields,ep_in)==50,"ep_in_state ABI");
_Static_assert(offsetof(UsbDeviceFields,ep_out)==51,"ep_out_state ABI");
_Static_assert(offsetof(UsbDeviceFields,bot_state)==54,"bot_state ABI");
_Static_assert(offsetof(UsbDeviceFields,command_flags)==56,"command_flags ABI");
_Static_assert(offsetof(UsbDeviceFields,configuration)==84,"configuration ABI");
_Static_assert(offsetof(UsbDeviceFields,interface_no)==105,"interface ABI");
_Static_assert(offsetof(UsbDeviceFields,control_pointer)==108,"control_pointer ABI");
_Static_assert(offsetof(UsbDeviceFields,control_remaining)==114,"control_remaining ABI");
_Static_assert(offsetof(UsbDeviceFields,control_count)==116,"control_count ABI");
_Static_assert(offsetof(UsbDeviceFields,control_reply[0])==124,"control_reply ABI");
_Static_assert(offsetof(UsbDeviceFields,cbw)==396,"cbw_bytes ABI");
_Static_assert(offsetof(UsbDeviceFields,command.cdb)==444,"cdb_bytes ABI");
_Static_assert(offsetof(UsbBot,host_bytes)==16,"host_transfer_bytes ABI");
_Static_assert(offsetof(UsbBot,io_flags)==32,"direction_state ABI");
