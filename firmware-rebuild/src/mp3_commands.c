/* SPDX-License-Identifier: Apache-2.0
 * Original player transport commands and seek slider synchronization. */
#include "native_mp3_commands.h"

static void reset_seek(void)
{
    SettingsSlider *s=MP3_UI->seek;
    s->SetRange(s,0,256,1);
    s=MP3_UI->seek;
    s->SetPos(s,0);
    s=MP3_UI->seek;
    s->Disable(s);
}

static void change_track(int window)
{
    if(MP3_MEDIA->stop_pending==1 && MP3_DIRECTION!=3){
        if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9])))){
            int i=native_gui_SendMessage(MP3_UI->list,0xf188,0,0);
            if(i==-1)return;
            mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,i);
            MP3_MEDIA->current=node;
            if((int)node==-1)return;
        }
        mp3_context c=MP3_MEDIA;
        if(native_mp3_ChooseTrack(c->head,&c->current)>=0)native_gui_InvalidateRect(window,0,1);
        return;
    }
    mp3_context c=MP3_MEDIA;
    int result=native_mp3_ChooseTrack(c->head,&c->current);
    c=MP3_MEDIA;
    int handle=c->audio_handle;
    if(handle){
        native_mp3_Stop(handle);
        c=MP3_MEDIA;
    }
    c->stop_pending=1;
    MP3_DURATION(c)=0;
    MP3_TIME(c)=0;
    if(result<0){
        reset_seek();
        native_gui_InvalidateRect(window,0,1);
        return;
    }
    unsigned secondary=MP3_SECONDARY;
    if(secondary)native_gui_PostMessage(secondary,0x66,0xff,0);
    native_gui_PostMessage(window,0x823,0,0);
}

static void play_or_resume(int window)
{
    mp3_context c=MP3_MEDIA;
    if(c->stop_pending==1){
        mp3_node current=c->current;
        if(!current)return;
        int handle=native_mp3_StartFile((char *)current->payload_address);
        c=MP3_MEDIA;
        c->audio_handle=handle;
        if(handle<0){
            c->stop_pending=1;
            if(handle==-11)native_gui_InvalidateRect(window,0,1);
            MP3_MEDIA->audio_handle=0;
            return;
        }
        native_audio_status status;
        native_runtime_memset((unsigned)&status,0,sizeof status);
        native_audio_GetStatus(MP3_MEDIA->audio_handle,&status);
        c=MP3_MEDIA;
        MP3_TIME(c)=status.CurrentTime;
        if(c->playback_mode==4 && status.TotalTime>10000)MP3_DURATION(c)=10000;
        else MP3_DURATION(MP3_MEDIA)=status.TotalTime<=999 ? 1000 : status.TotalTime;
        c=MP3_MEDIA;
        c->stop_pending=0;
        SettingsSlider *s=MP3_UI->seek;
        int end=native_runtime_map_divide(MP3_DURATION(c),1000);
        s->SetRange(s,0,end,1);
        s=MP3_UI->seek;
        s->SetPos(s,0);
        s=MP3_UI->seek;
        s->Enable(s);
        native_gui_InvalidateRect(window,0,1);
    }else{
        c=MP3_MEDIA;
        if(c->stop_pending==2){
            int handle=c->audio_handle;
            if(handle){
                native_audio_Resume(handle);
                SettingsSlider *s=MP3_UI->seek;
                s->Enable(s);
            }
        }
    }
    MP3_MEDIA->stop_pending=0;
}

RM_FN(native_mp3_Command)
void native_mp3_Command(int window,int msg,unsigned wp,unsigned lp)
{
    (void)lp;
    if(msg==0x823)play_or_resume(window);
    else if(msg==0x824){
        int handle=MP3_MEDIA->audio_handle;
        if(handle>0){
            native_mp3_Stop(handle);
            mp3_context c=MP3_MEDIA;
            c->stop_pending=1;
            MP3_DURATION(c)=0;
            MP3_TIME(c)=0;
            if(wp!=0xff)native_gui_InvalidateRect(window,0,0);
            reset_seek();
        }
        mp3_context c=MP3_MEDIA;
        c->audio_handle=0;
        if(c->playback_mode==4)c->playback_mode=0;
    }else if(msg==0x825){
        int handle=MP3_MEDIA->audio_handle;
        if(handle>0){
            native_mp3_Pause(handle);
            MP3_MEDIA->stop_pending=2;
            SettingsSlider *s=MP3_UI->seek;
            s->Disable(s);
        }
    }else if(msg==0x826)change_track(window);
}
