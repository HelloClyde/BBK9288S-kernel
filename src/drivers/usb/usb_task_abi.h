#include "native_options_ram.h"
#ifndef PRIVATE_USB_TASK_ABI_H
#define PRIVATE_USB_TASK_ABI_H
#include "native_ros_flag_calls.h"
#include "usb_control_abi.h"
extern volatile UsbLatchedInterrupts native_usb_irq_sample_bytes;
#define native_usb_application_active (native_boot_ram_options.connection)
int native_usb_system_notify(int id,volatile ros_mail_message *message);
int native_usb_system_busy(void);
void native_usb_cbi_step(void);
/* The task and transport share the original PSR operations. */
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_usb_ie_clear),void (*)(void)) &&
               __builtin_types_compatible_p(__typeof__(&native_usb_ie_set),void (*)(void)), "USB IE ABI");
void native_usb_collect_irq(void),native_usb_tick_irq_body(void),native_usb_decode_irq_flags(void),native_usb_decode_endpoint_flags(void);
void native_usb_attach_line(void),native_usb_disconnect_line(void),native_usb_connect(void),native_usb_bus_events(void),native_usb_bus_reset(void),native_usb_suspend(void),native_usb_poll_endpoints(void);
u32 native_usb_line_state(void);
__attribute__((noreturn)) void native_usb_task(void);
void native_usb_dma_irq(void),native_usb_timer0_irq(void),native_usb_timer1_irq(void),native_usb_task_entry(void),native_usb_irq(void);
#endif
