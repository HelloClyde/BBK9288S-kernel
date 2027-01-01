#ifndef PRIVATE_USB_CONTROL_ABI_H
#define PRIVATE_USB_CONTROL_ABI_H
#include "usb_transport_abi.h"
#include "native_usb_setup.h"
#define B16(a) (*(volatile u16*)(u32)(a))
extern const u8 native_usb_device_descriptor[],native_usb_config_descriptor[],native_usb_alternate_descriptors[];
#include "native_boot_io.h"
_Static_assert(__builtin_offsetof(struct StorageState,attach_timeout)==0x60 &&
               __builtin_offsetof(struct StorageState,descriptor)==0x64 &&
               __builtin_offsetof(struct StorageState,read_capacity)==0x74,
               "USB connection and descriptor state");
_Static_assert(sizeof(native_boot_ram_storage.descriptor)==16 &&
               sizeof(native_boot_ram_storage.read_capacity)==1,"USB access widths");
void native_usb_init(void),native_usb_soc_init(void),native_usb_soc_hook(void),native_usb_init_hook(void);
void native_usb_controller_init(void),native_usb_hardware_init(void),native_usb_descriptor_init(void),native_usb_software_reset(void);
void native_usb_device_state_init(void),native_usb_storage_state_init(void),native_usb_detach(void);
u32 native_usb_vbus(void),native_usb_register_test(u32);
void native_usb_ep0_step(void),native_usb_ep0_setup(void),native_usb_ep0_in_start(void),native_usb_ep0_in_wait(void);
void native_usb_ep0_out_wait(void),native_usb_ep0_out_read(void),native_usb_ep0_commit_out(void),native_usb_ep0_command(void);
void native_usb_ep0_status_start(void),native_usb_ep0_status_wait(void);
__attribute__((noreturn)) void native_usb_test_mode(void);
u32 native_usb_standard_request(void),native_usb_vendor_request(void),native_usb_get_status(void);
u32 native_usb_clear_feature(void),native_usb_set_feature(void),native_usb_set_address(void),native_usb_get_descriptor(void);
u32 native_usb_get_configuration(void),native_usb_set_configuration(void),native_usb_get_interface(void),native_usb_set_interface(void);
u32 native_usb_reject_request(void),native_usb_vendor_out(void),native_usb_vendor_in(void);
void native_usb_configure_endpoints(u32);
static inline void ep0_stall(void){USB_IO(ep0_in)|=1;USB_IO(ep0_out)|=1;}
enum {
    USB_DESCRIPTOR_RAM_START = 0x40,
    USB_ALT_COUNT = 1,
    USB_STRING_COUNT = sizeof(native_boot_ram_storage.descriptor)/sizeof(u32)
};
_Static_assert(USB_STRING_COUNT==4 &&
               sizeof(USB_DEVICE.string_indices)==USB_STRING_COUNT*sizeof(u16),
               "one descriptor pointer and one controller offset per string");
_Static_assert(offsetof(UsbDeviceFields,string_indices)+USB_STRING_COUNT*sizeof(u16)==
               offsetof(UsbDeviceFields,endpoint_address) &&
               offsetof(struct StorageState,descriptor)+USB_STRING_COUNT*sizeof(u32)==
               offsetof(struct StorageState,read_capacity),
               "adjacent controller and storage fields for selector four");

/* The original selector check admits value four. It reads the halfword
 * after the four controller offsets and the word after the four pointers.
 * Preserve those reads without forming out-of-bounds array subscripts.
 * The controller re-reads its byte register independently for each slot.
 */
#define USB_STRING_INDEX(n) native_usb_device_ram.halfwords[offsetof(UsbDeviceFields,string_indices)/sizeof(u16)+(n)]
typedef u32 UsbDescriptorWord __attribute__((__may_alias__));
static inline const u8 *usb_string_address(u32 slot)
{
    u32 base=(u32)&native_boot_ram_storage.descriptor[0];
    return (const u8 *)*(const volatile UsbDescriptorWord *)(base+slot*sizeof(u32));
}

/* The stored interface is padded to 16 bytes. Only the first nine bytes
 * go on the wire. The word at offset 12 points to padded endpoint records.
 * Keep the original low-byte selector even after a register re-read.
 */
static inline const u8 *usb_alternate_record(u32 slot)
{
    return native_usb_alternate_descriptors+(u8)slot*sizeof(UsbRomAlternate);
}
static inline const u8 *usb_endpoint_list(const u8 *record)
{
    return (const u8 *)*(const UsbDescriptorWord *)(record+offsetof(UsbRomAlternate,endpoints));
}
#endif
