#ifndef PRIVATE_USB_CONTROL_ABI_H
#define PRIVATE_USB_CONTROL_ABI_H
#include "usb_transport_abi.h"
#define B16(a) (*(volatile u16*)(u32)(a))
extern const u8 native_usb_device_descriptor[],native_usb_config_descriptor[],native_usb_alternate_descriptors[];
extern volatile u32 native_usb_string_pointers[];
u32 native_memset(u32,u32,u32);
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
static inline void ep0_stall(void){P8(0x3a)|=1;P8(0x3b)|=1;}
static inline u32 descriptor_pointer(u32 alt){return *(const u32*)(native_usb_alternate_descriptors+(u8)alt*16+12);}
#endif
