/* SPDX-License-Identifier: Apache-2.0
 * Alarm file and audio callbacks from the original alarm dispatcher. */
#include "native_fault_alarm_rom.h"
#include "native_service_ram.h"
#include "native_gui_power_begin_alarm.h"
#include "native_gui_power_media.h"
#define ALARM_HANDLE (native_alarm_Dispatch.handle)
#define ALARM_PENDING (native_alarm_Dispatch.pending)

static void make_default_record(alarm_settings_record *out)
{
    alarm_settings_record record,copy;
    record.date.year=2006;
    record.date.month=5;
    record.date.day=1;
    record.date.week=record.date.reserved=0;
    native_runtime_memset(AL_ADDR(&record.time),0,8);
    record.time.dayfrom1900=(unsigned short)((unsigned)native_alarm_DaysFromOrigin(2006,5,1)+0x6937u);
    record.label[0]=*(const volatile char *)BBK_ALARM_FIELD(blank);
    record.label[1]=*(const volatile char *)BBK_ALARM_FIELD(blank[1]);
    native_runtime_memset(AL_ADDR(record.label+2),0,11);
    native_runtime_memcpy(AL_ADDR(record.path),AL_ADDR(AL_DEFAULT_LABEL),9);
    native_runtime_memset(AL_ADDR(record.path+9),0,191);
    /* The original default path does not produce private padding byte 227. */
    native_runtime_memcpy(AL_ADDR(&copy),AL_ADDR(&record),sizeof(record));
    native_runtime_memcpy(AL_ADDR(out),AL_ADDR(&copy),sizeof(copy));
}

BEGIN_ALARM_FN(native_gui_power_LoadAlarmRecord)
int native_gui_power_LoadAlarmRecord(alarm_settings_record *out,unsigned index)
{
    struct u_FAT_FILE *file;
    /* 02067048 uses unsigned <=5, including index 5 despite five settings. */
    if(index>5u)return -2;
    int opened=native_alarm_OpenSettings(&file);
    if(opened!=1){
        if(!opened)make_default_record(out);
        return opened;
    }
    native_fs_fseek(file,200u+228u*index,0);
    /* Factory ignores the read count and validates the caller's output. */
    (void)native_fs_fread(out,228u,1,file);
    native_fs_fclose(file);
    if((short)native_alarm_ValidateRecord(out))return 1;
    make_default_record(out);
    (void)native_fs_remove(AL_PATH);
    (void)native_alarm_WriteDefaults();
    return 0;
}

BEGIN_ALARM_FN(native_gui_power_AlarmFinished)
int native_gui_power_AlarmFinished(int handle,int error)
{
    (void)error;
    if(handle)(void)native_audio_Close(handle);
    ALARM_HANDLE=0;
    return 1;
}

BEGIN_ALARM_FN(native_gui_power_PlayDefaultAlarm)
void native_gui_power_PlayDefaultAlarm(void)
{
    native_audio_status status;
    (void)native_audio_GetStatus(0,&status);
    int handle=status.IsRunning;
    if(handle){
        /* Mode 9 passes no file name. Preserve the original sparse input. */
        native_audio_open_param open;
        open.Type=0;
        open.Mode=9;
        open.FinishedProc=native_gui_power_AlarmFinished;
        open.LyricProc=0;
        handle=native_audio_Open(&open);
    }
    ALARM_HANDLE=handle;
}

BEGIN_ALARM_FN(native_gui_power_PlayAlarmPath)
void native_gui_power_PlayAlarmPath(const char *path)
{
    native_audio_open_param open;
    native_gui_power_play_params play;
    if(native_runtime_strcmp(AL_ADDR(path),AL_ADDR(AL_DEFAULT_LABEL))){
        open.Filename=(char *)path;
        open.Type=-1;
        open.Mode=1;
        open.FinishedProc=native_gui_power_AlarmFinished;
        open.LyricProc=0;
        play.Start=0;
        play.End=0;
        play.Loop=0;
        ALARM_HANDLE=native_audio_Open(&open);
    }else{
        ALARM_HANDLE=0;
        open.ErrCode=0;
    }
    int handle=ALARM_HANDLE;
    if(handle){
        (void)native_audio_Play(handle,&play);
        ALARM_PENDING=1;
    }else{
        if(open.ErrCode==8)(void)native_audio_CloseAll();
        else native_gui_power_PlayDefaultAlarm();
        ALARM_PENDING=0;
    }
}

BEGIN_ALARM_FN(native_gui_power_StopAlarmAudio)
void native_gui_power_StopAlarmAudio(void)
{
    int handle=ALARM_HANDLE;
    if(handle){
        (void)native_audio_Stop(handle);
        (void)native_audio_Close(ALARM_HANDLE);
        ALARM_HANDLE=0;
    }
}

__attribute__((used,aligned(4),section(".bss.native_alarm_Dispatch")))
__typeof__(native_alarm_Dispatch) native_alarm_Dispatch;
_Static_assert(sizeof(native_alarm_Dispatch)==12,"alarm_Dispatch extent");
