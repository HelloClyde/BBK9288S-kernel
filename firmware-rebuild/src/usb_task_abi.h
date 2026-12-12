#ifndef PRIVATE_USB_TASK_ABI_H
#define PRIVATE_USB_TASK_ABI_H
#include "usb_control_abi.h"
extern volatile u8 native_usb_irq_sample_bytes[];
extern volatile u32 native_usb_attach_timeout,native_usb_application_active;
extern volatile u8 native_usb_volume_seen;
struct ros_mail_message;
int native_ros_snd_msg(int,volatile struct ros_mail_message*),native_ros_set_flg(int,u32),native_ros_iset_flg(int,u32),native_ros_clr_flg(int,u32);
int native_ros_twai_flg(volatile u32*,int,u32,u32,int);
u32 native_memcpy(u32,u32,u32);
int native_usb_system_notify(int,volatile void*),native_usb_system_busy(void),native_fs_refresh_cache(void);
void native_usb_cbi_step(void);
/* Frozen54 legacy cpu_enable/cpu_disable names are reversed. New code uses
 * literal IE-set/clear names; private imports bind the same original bytes. */
void native_usb_ie_set(void),native_usb_ie_clear(void);
void native_usb_collect_irq(void),native_usb_tick_irq_body(void),native_usb_decode_irq_flags(void),native_usb_decode_endpoint_flags(void);
void native_usb_attach_line(void),native_usb_disconnect_line(void),native_usb_connect(void),native_usb_bus_events(void),native_usb_bus_reset(void),native_usb_suspend(void),native_usb_poll_endpoints(void);
u32 native_usb_line_state(void);
__attribute__((noreturn)) void native_usb_task(void);
void native_usb_dma_irq(void),native_usb_timer0_irq(void),native_usb_timer1_irq(void),native_usb_task_entry(void),native_usb_irq(void);
#endif
