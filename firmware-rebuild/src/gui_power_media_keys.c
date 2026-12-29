/* SPDX-License-Identifier: Apache-2.0
 * Hardware media keys, file selection and original playback calls. */
#include "native_media_addresses.h"
#include "native_gui_power_media.h"
#include "settings_config_abi.h"
#define MEDIA_FN(n) __attribute__((used,noinline,section(".c_" #n)))
static const unsigned char media_blm_extension[]="blm";
MEDIA_FN(native_gui_power_OpenCurrentMedia)
int native_gui_power_OpenCurrentMedia(volatile native_gui_power_media_context_prefix *context)
{
    native_audio_open_param open;
    native_gui_power_play_params play;
    unsigned char extension[4]; /* Missing-dot original input can leave this unwritten. */
    open.Type=-1;
    open.Mode=1;
    open.Filename=(char *)context->current->payload_address;
    open.FinishedProc=native_gui_power_MediaFinished;
    unsigned original_state=context->state;
    if(original_state==1u){
        open.LyricProc=0;
    }else if(original_state==0u){
        unsigned filename=context->current->payload_address;
        unsigned index=native_runtime_strlen(filename)-1u;
        while(index!=~0u){
            unsigned dot=filename+index;
            if(*(const signed char *)dot=='.'){
                extension[0]=*(const unsigned char *)(dot+1u);
                extension[1]=*(const unsigned char *)(dot+2u);
                extension[2]=*(const unsigned char *)(dot+3u);
                extension[3]=0;
                (void)native_gui_power_LowercaseExtension(extension);
                break;
            }
            --index;
        }
        if(native_runtime_strcmp((unsigned)media_blm_extension,(unsigned)extension)){
            context->blm_file=0;
            open.LyricProc=native_gui_power_MediaLyricChanged;
        }else{
            context->blm_file=1;
            open.LyricProc=0;
        }
    }
    /* Factory leaves SamplingRate,DataReqProc,ErrCode and unsupported-state
     * LyricProc unproduced. No memset or zero aggregate initializer here. */
    play.Start=0;
    play.End=context->playback_mode==4u?10000L:0L;
    play.Loop=1;
    int handle=native_audio_Open(&open);
    if(!handle)return -1;
    if(!native_audio_Play(handle,&play)){
        (void)native_audio_Close(handle);
        return -1;
    }
    if(context->state==0u){
        const native_gui_power_lyric_tag *tag=native_audio_GetLyric(0);
        if(tag&&!context->blm_file){
            long original_length=tag->Length;
            unsigned count=original_length>1023L?1024u:(unsigned)original_length;
            context->text_length=count;
            unsigned destination=(unsigned)&context->lyric_text[0];
            (void)native_runtime_memcpy(destination,(unsigned)tag->CurText,count);
            *(volatile unsigned char *)(destination+count)=0;
            context->has_text=1;
        }else{
            (void)native_runtime_memset((unsigned)&context->lyric_text[0],0,4);
            context->has_text=0;
            context->text_length=0;
        }
    }
    context->audio_handle=(unsigned)handle;
    context->stop_pending=0;
    return 0;
}
MEDIA_FN(native_gui_power_StopMediaContext)
void native_gui_power_StopMediaContext(volatile native_gui_power_media_context_prefix *context)
{
    unsigned handle=context->audio_handle;
    if(handle){
        (void)native_audio_Stop((int)handle);
        (void)native_audio_Close((int)context->audio_handle);
        context->stop_pending=1;
    }
}
MEDIA_FN(native_gui_power_ProcessHardwareKeys)
int native_gui_power_ProcessHardwareKeys(const struct native_gui_power_keys6 *keys)
{
    volatile native_gui_power_media_context_prefix *context=(volatile native_gui_power_media_context_prefix *)BBK_MP3_CONTEXT_BASE;
    const volatile unsigned char *pressed=(const volatile unsigned char *)keys;
    if(context->state!=1u){
        if((unsigned char)native_gui_power_ModalWaitActive()!=1u)return 0;
    }
    if(!context->audio_handle)return 0;
    if(context->stop_pending)return 0;
    if((unsigned char)native_gui_power_ModalWaitActive()==1u)context->modal_key_seen=1;
    if(!keys)return 0;
    if(pressed[3]==1u){
        unsigned volume=native_settings_SecondaryVolumePercent();
        unsigned next=volume+10u;
        if((int)next>98)next=99;
        (void)native_settings_SetSecondaryVolume((unsigned char)next,0);
        return 0;
    }
    if(pressed[2]==1u){
        unsigned volume=native_settings_SecondaryVolumePercent();
        unsigned next=volume>10u?volume-10u:0u;
        (void)native_settings_SetSecondaryVolume((unsigned char)next,0);
        return 0;
    }
    if(pressed[1]!=1u&&pressed[0]!=1u)return 0;
    native_gui_power_media_node_addr cursor=context->current;
    native_gui_power_media_node_addr initial=cursor;
    native_gui_power_StopMediaContext(context);
    if(pressed[1]==1u){
        /* Original initial step deliberately reads a non-NULL link twice. */
        if(!cursor->link12)cursor=context->tail;
        else cursor=cursor->link12;
        while(cursor!=initial){
            if(cursor->eligible==1u){
                context->current=cursor;
                if(!native_gui_power_OpenCurrentMedia(context))return 0;
                cursor->eligible=0;
            }
            /* Subsequent loop steps capture that link once. */
            native_gui_power_media_node_addr link=cursor->link12;
            cursor=link?link:context->tail;
        }
        goto initial_node;
    }
    if(pressed[0]==1u){
        if(!cursor->link8)cursor=context->head;
        else cursor=cursor->link8;
        while(cursor!=initial){
            if(cursor->eligible==1u){
                context->current=cursor;
                if(!native_gui_power_OpenCurrentMedia(context))return 0;
                cursor->eligible=0;
            }
            native_gui_power_media_node_addr link=cursor->link8;
            cursor=link?link:context->head;
        }
        goto initial_node;
    }
    goto exhausted;
initial_node:
    if(cursor->eligible==1u){
        context->current=cursor;
        if(!native_gui_power_OpenCurrentMedia(context))return 0;
        cursor->eligible=0;
    }
exhausted:
    context->head=native_gui_power_FreeMediaNodes(context->head);
    context->current=0;
    context->tail=0;
    context->state=0;
    context->audio_handle=0;
    return -1;
}
