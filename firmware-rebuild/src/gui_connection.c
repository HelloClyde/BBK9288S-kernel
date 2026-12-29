#include "native_key_scan_ram.h"
#include "native_power_registers.h"
#include "native_usb_window_ram.h"
#include "native_options_ram.h"
#include "native_usb_message.h"
/* SPDX-License-Identifier: Apache-2.0
 * Complete private connection-packet consumer and its hardware actions.
 * MMIO is left at the original widths and in the original order. */
#include "native_gui_connection.h"
#include "gui_event_internal.h"
#undef FN
#include "native_launcher.h"
#include "native_runtime.h"
#include "fs_stream_abi.h"
#define CONNECTION_FN(n) __attribute__((used,noinline,section(".c_" #n)))

CONNECTION_FN(native_gui_connection_EnableInputInterrupts)
void native_gui_connection_EnableInputInterrupts(void)
{
    C33_INTERRUPT.flags[7]|=12;
    C33_INTERRUPT.flags[0]|=16;
    C33_INTERRUPT.enable[0]|=16;
    C33_INTERRUPT.enable[7]|=12;
}
CONNECTION_FN(native_gui_connection_DisableInputInterrupts)
void native_gui_connection_DisableInputInterrupts(void)
{
    native_key_scan_started=0;native_key_scan_stable=0;
    C33_INTERRUPT.enable[5]&=0xfd;
    C33_POWER_TIMER.period&=0xfe;
    C33_INTERRUPT.flags[5]|=2;
    C33_POWER_TIMER.period|=2;
    C33_INTERRUPT.enable[0]&=0xef;
    C33_INTERRUPT.enable[7]&=0xf3;
    C33_INTERRUPT.flags[7]|=12;
    C33_INTERRUPT.flags[0]|=16;
}
CONNECTION_FN(native_gui_connection_MaskTouchTransition)
void native_gui_connection_MaskTouchTransition(void)
{
    C33_INTERRUPT.flags[7]=16;
    C33_INTERRUPT.enable[7]&=0xef;
}
CONNECTION_FN(native_gui_connection_EnableTimerSource)
void native_gui_connection_EnableTimerSource(void)
{C33_TIMERS[2].control|=1;}
CONNECTION_FN(native_gui_connection_DisableTimerSource)
void native_gui_connection_DisableTimerSource(void)
{C33_INTERRUPT.flags[3]|=4;C33_TIMERS[2].control&=0xfe;}

CONNECTION_FN(native_gui_connection_ProcessPacket)
void native_gui_connection_ProcessPacket(native_addr32 packet_address)
{
    struct { UsbMessageFields fields; native_u8 padding[2]; } packet;
    _Static_assert(sizeof(packet)==12,"factory receive buffer");
    native_runtime_memcpy((unsigned)&packet.fields,packet_address,sizeof(packet.fields));
    if(packet.fields.family!=BBK_USB_NOTICE_FAMILY)return;
    if(packet.fields.event==BBK_USB_ATTACHED){
        USB_SESSION.reply=USB_SESSION.command;
        USB_SESSION.accepted=1;USB_SESSION.reply_ready=1;
        USB_SESSION.pending=0;native_boot_ram_options.connected=1;
        native_boot_ram_options.connection=1;
        native_gui_connection_MaskTouchTransition();
        native_gui_connection_DisableInputInterrupts();
        native_gui_PostMessage((int)native_usb_DiskWindow,BBK_USB_WINDOW_ATTACH,0,0);
        native_gui_connection_DisableTimerSource();
    }else if(packet.fields.event==BBK_USB_DETACHED){
        USB_SESSION.pending=0;native_boot_ram_options.connected=0;
        native_boot_ram_options.connection=0;
        native_fs_refresh_cache();
        native_gui_event_AcknowledgeTouch();
        native_gui_connection_EnableInputInterrupts();
        native_launcher_scan_downloaded();
        native_gui_PostMessage((int)native_usb_DiskWindow,BBK_USB_WINDOW_DETACH,0,0);
        native_gui_connection_EnableTimerSource();
    }
}
