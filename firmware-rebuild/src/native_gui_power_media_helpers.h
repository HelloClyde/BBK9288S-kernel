/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_POWER_MEDIA_HELPERS_H
#define NATIVE_GUI_POWER_MEDIA_HELPERS_H
#include "native_gui_power_media_types.h"
#include "native_recovered_calls.h"
unsigned native_gui_power_ModalWaitActive(void);
native_gui_power_media_node_addr native_gui_power_FreeMediaNodes(native_gui_power_media_node_addr head);
unsigned char *native_gui_power_LowercaseExtension(unsigned char *text);
int native_gui_power_MediaLyricChanged(const native_gui_power_lyric_tag *tag);
void native_runtime_free(unsigned);
#include "native_runtime_bytes.h"
#endif
