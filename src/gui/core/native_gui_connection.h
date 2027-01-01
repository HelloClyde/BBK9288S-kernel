/* SPDX-License-Identifier: Apache-2.0
 * System-connection event ABI, verified from the six original bodies.
 * Enable/DisableInputInterrupts match actual public SDK Enable/DisableKeyBoard
 * fields600/604. The other four interfaces use private original contracts. */
#ifndef NATIVE_GUI_CONNECTION_H
#define NATIVE_GUI_CONNECTION_H
#include "native_gui_queue.h"
void native_gui_connection_ProcessPacket(native_addr32);
void native_gui_connection_EnableInputInterrupts(void);
void native_gui_connection_DisableInputInterrupts(void);
void native_gui_connection_MaskTouchTransition(void);
void native_gui_connection_EnableTimerSource(void);
void native_gui_connection_DisableTimerSource(void);
#endif
