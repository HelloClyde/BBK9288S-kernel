/* SPDX-License-Identifier: Apache-2.0
 * Media sequence, random ordering and actual Audio callback from 0206283E.
 * Keep two distinct error policies for background and modal playback. */
#include "native_power_display_ram.h"
#include "native_media_addresses.h"
#include "native_gui_power_media.h"
#include "rtc_driver_abi.h"

#define MEDIA_FN(n) __attribute__((used,noinline,section(".c_" #n)))
/* The startup flag shares its word with the media sequence seed. */
#define MEDIA_GLOBAL ((volatile native_gui_power_media_context_prefix *)BBK_MP3_CONTEXT_BASE)
#define MEDIA_WINDOW (*(const volatile unsigned *)BBK_MP3_CONTROLS_BASE)
#define MEDIA_OWNER  (*(const volatile unsigned *)BBK_MP3_CONTROLS_WINDOW_ADDR)

MEDIA_FN(native_runtime_SeedRandom)
void native_runtime_SeedRandom(unsigned seed)
{
    native_runtime_initialized=seed;
}

MEDIA_FN(native_runtime_Random)
unsigned native_runtime_Random(void)
{
    unsigned next=native_runtime_initialized*0x41c64e6du+0x3039u;
    native_runtime_initialized=next;
    /* 02098FB4 is the unsigned quotient despite the historical alias. */
    return native_runtime_signed_divide(next,0xffffu)&0x7fffu;
}

MEDIA_FN(native_gui_power_RandomIndex)
int native_gui_power_RandomIndex(int count)
{
    _Alignas(4) time_settings_rtc_time time;
    /* Original stores its unused calendar at the physical address 0.
     * Keep the existing integer-address RTC boundary used by the FAT layer. */
    native_rtc_read_calendar_words((unsigned)&time,0);
    native_runtime_SeedRandom(60u*time.minute+time.second);
    return (int)native_runtime_signed_remainder(native_runtime_Random(),(unsigned)count);
}

MEDIA_FN(native_gui_power_CountMedia)
int native_gui_power_CountMedia(native_gui_power_media_node_addr head)
{
    if(!head)return -1;
    unsigned count=0;
    do {
        head=head->link8;
        ++count;
    } while(head);
    return (int)count;
}

MEDIA_FN(native_gui_power_AdvanceMedia)
int native_gui_power_AdvanceMedia(volatile native_gui_power_media_context_prefix *context)
{
    if(!context||!context->head)return -1;
    native_gui_power_media_node_addr cursor=context->current;
    unsigned mode=context->playback_mode;
    if(mode==2u)goto commit;
    if(mode==3u)goto wrap;
    if(!mode){
        cursor=cursor->link8;
        if(!cursor)return -1;
        goto commit;
    }
    mode=context->playback_mode;
    if(mode==1u){
        int offset=native_gui_power_RandomIndex((int)context->node_count);
        unsigned step=0,at_tail=0;
        while((int)step<=offset){
            native_gui_power_media_node_addr next=cursor->link8;
            if(!next){at_tail=1;break;}
            cursor=next;
            ++step;
        }
        if(!at_tail)cursor=cursor->link12;
        if(cursor!=context->current)goto commit;
wrap:
        if(cursor->link8)cursor=cursor->link8;
        else cursor=context->head;
    }else if(mode==4u){
        /* The original clears the global mode, even for another context. */
        if(!cursor->link8){MEDIA_GLOBAL->playback_mode=0;return -1;}
        cursor=cursor->link8;
        if(!cursor->link8)MEDIA_GLOBAL->playback_mode=0;
    }
commit:
    context->current=cursor;
    return 0;
}

static void notify_media_window(void)
{
    unsigned window=MEDIA_WINDOW;
    if(window)(void)native_gui_PostMessage((int)window,0x66,0,0);
}

MEDIA_FN(native_gui_power_MediaFinished)
int native_gui_power_MediaFinished(int handle,int error)
{
    volatile native_gui_power_media_context_prefix *context=MEDIA_GLOBAL;
    context->has_text=0;
    unsigned background=context->state;
    (void)native_audio_Close(handle);
    if(background==1u){
        context->stop_pending=1;
        if(!error&&!native_gui_power_AdvanceMedia(context)){
            int result=native_gui_power_OpenCurrentMedia(context);
            if(!result)return 0;
            if(result==-1&&(int)context->node_count>1){
                unsigned i=0;
                while((int)i<(int)context->node_count){
                    if(native_gui_power_AdvanceMedia(context)){
                        i=context->node_count;
                    }else if(native_gui_power_OpenCurrentMedia(context)){
                        ++i;
                        continue;
                    }
                    if((int)i<(int)context->node_count)return 0;
                    break;
                }
            }
        }
        context->head=native_gui_power_FreeMediaNodes(context->head);
        context->current=0;
        context->tail=0;
        context->state=0;
        context->audio_handle=0;
        return -1;
    }
    if(error){
        notify_media_window();
        if((unsigned char)native_gui_power_ModalWaitActive()==1u)context->modal_key_seen=1;
        (void)native_gui_PostMessage((int)MEDIA_OWNER,0x824,0,0);
        return -1;
    }
    context->audio_handle=0;
    if((unsigned char)native_gui_power_ModalWaitActive()!=1u){
        (void)native_gui_PostMessage((int)MEDIA_OWNER,0x826,0,0);
        notify_media_window();
        return 0;
    }
    context->modal_key_seen=1;
    context->stop_pending=1;
    context->node_count=(unsigned)native_gui_power_CountMedia(context->head);
    int result=native_gui_power_AdvanceMedia(context);
    if(result)return result;
    result=native_gui_power_OpenCurrentMedia(context);
    if(result!=-1)return result;
    /* The count itself is the return carrier on these early exits. */
    int count=(int)context->node_count;
    if(count<=1)return count;
    unsigned i=0;
    while((int)i<count){
        (void)native_gui_power_AdvanceMedia(context);
        if(!native_gui_power_OpenCurrentMedia(context)){
            count=(int)context->node_count;
            return (int)i>=count?count:0;
        }
        ++i;
        count=(int)context->node_count;
    }
    return count;
}
