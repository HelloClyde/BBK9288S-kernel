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
#define CONNECTION_BYTE(a) (*(volatile unsigned char*)(unsigned)(a))
#define CONNECTION_WORD(a) (*(volatile unsigned*)(unsigned)(a))

CONNECTION_FN(native_gui_connection_EnableInputInterrupts)
void native_gui_connection_EnableInputInterrupts(void)
{
    CONNECTION_BYTE(0x40287)|=12;
    CONNECTION_BYTE(0x40280)|=16;
    CONNECTION_BYTE(0x40270)|=16;
    CONNECTION_BYTE(0x40277)|=12;
}
CONNECTION_FN(native_gui_connection_DisableInputInterrupts)
void native_gui_connection_DisableInputInterrupts(void)
{
    CONNECTION_BYTE(0x22681f4)=0;CONNECTION_BYTE(0x22681f6)=0;
    CONNECTION_BYTE(0x40275)&=0xfd;
    CONNECTION_BYTE(0x40164)&=0xfe;
    CONNECTION_BYTE(0x40285)|=2;
    CONNECTION_BYTE(0x40164)|=2;
    CONNECTION_BYTE(0x40270)&=0xef;
    CONNECTION_BYTE(0x40277)&=0xf3;
    CONNECTION_BYTE(0x40287)|=12;
    CONNECTION_BYTE(0x40280)|=16;
}
CONNECTION_FN(native_gui_connection_MaskTouchTransition)
void native_gui_connection_MaskTouchTransition(void)
{
    CONNECTION_BYTE(0x40287)=16;
    CONNECTION_BYTE(0x40277)&=0xef;
}
CONNECTION_FN(native_gui_connection_EnableTimerSource)
void native_gui_connection_EnableTimerSource(void)
{CONNECTION_BYTE(0x48196)|=1;}
CONNECTION_FN(native_gui_connection_DisableTimerSource)
void native_gui_connection_DisableTimerSource(void)
{CONNECTION_BYTE(0x40283)|=4;CONNECTION_BYTE(0x48196)&=0xfe;}

CONNECTION_FN(native_gui_connection_ProcessPacket)
void native_gui_connection_ProcessPacket(native_addr32 packet_address)
{
    unsigned char packet[12];
    native_runtime_memcpy((unsigned)packet,packet_address,10);
    if(packet[8]!=3)return;
    if(packet[9]==3){
        CONNECTION_BYTE(0x2268204)=CONNECTION_BYTE(0x2268200);
        CONNECTION_BYTE(0x2268206)=1;CONNECTION_BYTE(0x2268205)=1;
        CONNECTION_BYTE(0x2268201)=0;CONNECTION_BYTE(0x238f16c)=1;
        CONNECTION_WORD(0x238f168)=1;
        native_gui_connection_MaskTouchTransition();
        native_gui_connection_DisableInputInterrupts();
        native_gui_PostMessage((int)CONNECTION_WORD(0x23807a4),0x831,0,0);
        native_gui_connection_DisableTimerSource();
    }else if(packet[9]==4){
        CONNECTION_BYTE(0x2268201)=0;CONNECTION_BYTE(0x238f16c)=0;
        CONNECTION_WORD(0x238f168)=0;
        native_fs_refresh_cache();
        native_gui_event_AcknowledgeTouch();
        native_gui_connection_EnableInputInterrupts();
        native_launcher_scan_downloaded();
        native_gui_PostMessage((int)CONNECTION_WORD(0x23807a4),0x832,0,0);
        native_gui_connection_EnableTimerSource();
    }
}
