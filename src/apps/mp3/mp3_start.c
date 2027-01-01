/* SPDX-License-Identifier: Apache-2.0
 * Foreground file opening, format checks and callbacks. These differ from
 * the background player in their error handling and duration checks. */
#include "native_player_captions_rom.h"
#include "native_mp3_commands.h"

RM_FN(native_mp3_Pause)
int native_mp3_Pause(int handle)
{
    if(MP3_MEDIA->stop_pending)return -1;
    native_audio_Pause(handle);
    return 0;
}

RM_FN(native_mp3_Lowercase)
unsigned char *native_mp3_Lowercase(unsigned char *text)
{
    for(unsigned i=0;i<native_runtime_strlen((unsigned)text);++i){
        unsigned c=text[i];
        if((unsigned char)(c-'A')<=25)text[i]=(unsigned char)(c+32);
    }
    return text;
}

static void file_notice(unsigned address)
{
    RM_MESSAGE_BOX(native_gui_GetActiveWindow(),address,MP3_MESSAGE(alert),0x100000u);
}

RM_FN(native_mp3_StartFile)
int native_mp3_StartFile(char *filename)
{
    native_audio_open_param open;
    native_audio_play_param play;
    unsigned char extension[4];
    open.Filename=filename;
    open.Type=-1;
    open.Mode=1;
    open.FinishedProc=native_gui_power_MediaFinished;
    /* The stock application expects a path with a three-byte extension.
     * Do not synthesize a format selection for missing extensions. */
    unsigned index=native_runtime_strlen((unsigned)filename);
    while(index){
        --index;
        if(filename[index]=='.'){
            extension[0]=filename[index+1];
            extension[1]=filename[index+2];
            extension[2]=filename[index+3];
            extension[3]=0;
            native_mp3_Lowercase(extension);
            break;
        }
    }
    if(native_runtime_strcmp(BBK_PLAYER_OPEN_TEXT(extension),(unsigned)extension)){
        MP3_MEDIA->blm_file=0;
        open.LyricProc=native_gui_power_MediaLyricChanged;
    }else{
        MP3_MEDIA->blm_file=1;
        open.LyricProc=0;
    }
    play.Start=0;
    play.End=MP3_MEDIA->playback_mode==4 ? 10000 : 0;
    play.Loop=1;
    int handle=native_audio_Open(&open);
    if(!handle){
        if(open.ErrCode!=2 && open.ErrCode!=7 && open.ErrCode!=5)return -11;
        MP3_MEDIA->current->eligible=0;
        MP3_DIRECTION=3;
        if(open.ErrCode==2 || open.ErrCode==5)file_notice(BBK_PLAYER_OPEN_TEXT(unsupported));
        if(open.ErrCode==7)file_notice(BBK_PLAYER_OPEN_TEXT(missing));
        native_gui_PostMessage(MP3_UI->window,0x826,0,0);
        return -1;
    }
    native_audio_status status;
    native_runtime_memset((unsigned)&status,0,sizeof status);
    native_audio_GetStatus(handle,&status);
    if(status.TotalTime<=4999){
        native_audio_Close(handle);
        file_notice(BBK_PLAYER_OPEN_TEXT(too_short));
        MP3_MEDIA->current->eligible=0;
        MP3_DIRECTION=3;
        native_gui_PostMessage(MP3_UI->window,0x826,0,0);
        return -1;
    }
    if(native_audio_Play(handle,&play)!=1){
        native_audio_Close(handle);
        return -11;
    }
    const native_audio_lyric_tag *tag=native_audio_GetLyric(0);
    mp3_context c;
    if(tag && !MP3_MEDIA->blm_file){
        long length=tag->Length;
        unsigned n=length>1023 ? 1024u : (unsigned)length;
        unsigned dest=(unsigned)MP3_MEDIA+0x14u;
        native_runtime_memcpy(dest,(unsigned)tag->CurText,n);
        RM_B((unsigned)MP3_MEDIA+0x14u+n)=0;
        c=MP3_MEDIA;
        c->text_length=n;
        c->has_text=1;
    }else{
        native_runtime_memset((unsigned)MP3_MEDIA+0x14u,0,4);
        c=MP3_MEDIA;
        c->text_length=0;
        c->has_text=0;
    }
    return handle;
}

RM_FN(native_mp3_ProbeFile)
int native_mp3_ProbeFile(char *filename)
{
    struct {native_audio_open_param open; native_audio_play_param play;} params;
    params.open.Filename=filename;
    params.open.Type=-1;
    params.open.Mode=1;
    params.open.FinishedProc=0;
    params.open.LyricProc=0;
    params.play.Start=0;
    params.play.End=0;
    params.play.Loop=1;
    int handle=native_audio_Open(&params.open);
    if(!handle)return params.open.ErrCode;
    native_audio_Close(handle);
    return 0;
}
