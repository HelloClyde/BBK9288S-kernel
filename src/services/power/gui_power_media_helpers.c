/* SPDX-License-Identifier: Apache-2.0
 * Media context helpers used by the stock key and playback paths. */
#include "native_power_display_ram.h"
#include "native_media_addresses.h"
#include "native_gui_power_media_helpers.h"
#define MEDIA_FN(n) __attribute__((used,noinline,section(".c_" #n)))
MEDIA_FN(native_gui_power_LowercaseExtension)
unsigned char *native_gui_power_LowercaseExtension(unsigned char *text)
{
    for(unsigned i=0;i<native_runtime_strlen((unsigned)text);++i){
        unsigned byte=text[i];
        if((unsigned char)(byte-65u)<=25u)text[i]=(unsigned char)(byte+32u);
    }
    return text;
}
MEDIA_FN(native_gui_power_MediaLyricChanged)
int native_gui_power_MediaLyricChanged(const native_gui_power_lyric_tag *tag)
{
    volatile native_gui_power_media_context_prefix *context=(volatile native_gui_power_media_context_prefix *)BBK_MP3_CONTEXT_BASE;
    long original_length=tag->Length;
    unsigned count=original_length>1023L?1024u:(unsigned)original_length;
    unsigned destination=(unsigned)&context->lyric_text[0];
    (void)native_runtime_memcpy(destination,(unsigned)tag->CurText,count);
    context->has_text=1;
    *(volatile unsigned char *)(destination+count)=0;
    context->text_length=count;
    unsigned window=*(const volatile unsigned *)BBK_MP3_CONTROLS_BASE;
    if(window)(void)native_gui_InvalidateRect(window,0,0);
    return 1;
}
MEDIA_FN(native_gui_power_ModalWaitActive)
unsigned native_gui_power_ModalWaitActive(void)
{
    unsigned flag=native_power_wait_flags.modal_active;
    return flag!=0;
}
MEDIA_FN(native_gui_power_FreeMediaNodes)
native_gui_power_media_node_addr native_gui_power_FreeMediaNodes(native_gui_power_media_node_addr head)
{
    native_gui_power_media_node_addr cursor=head;
    while(cursor){
        native_gui_power_media_node_addr old=cursor;
        cursor=old->link8;
        native_runtime_free(old->payload_address);
        native_runtime_free((unsigned)old);
    }
    return 0;
}
