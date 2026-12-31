/* Original2066F0C..67040: exact five-record Ebbinghaus review reminder scan. */
#include "native_fault_alarm_rom.h"
#include "native_service_ram.h"
#include "native_system_core_backends.h"
#define REVIEW_FN(n) __attribute__((used,noinline,section(".c_" #n)))

REVIEW_FN(native_launcher_CheckReviewReminder)
int native_launcher_CheckReviewReminder(void)
{
    unsigned inactive=0;
    struct u_FAT_FILE *file=native_fs_fopen((const char *)BBK_ALARM_FIELD(review_file),(const char *)BBK_ALARM_FIELD(read_binary));
    if(!file)return -1;
    unsigned buffer=native_runtime_malloc(0x1cc1u);
    if(!buffer){(void)native_fs_fclose(file);return -2;}
    unsigned read=native_fs_fread((void *)buffer,0x1cc1u,1,file);
    (void)native_fs_fclose(file);
    if(!read){(void)native_runtime_free(buffer);return -1;}

    native_review_frame1088 frame;
    native_rtc_GetCurrDateTime(&frame.current_time,&frame.current_date);
    for(unsigned row=0;row<=4;row++){
        (void)native_runtime_memcpy((unsigned)&frame.prefix,buffer+1u+row*0x5c0u,0x430u);
        const volatile native_review_prefix1072 *record=&frame.prefix;
        if(!record->active){inactive++;continue;}
        for(unsigned slot=0;slot<=4;slot++){
            if(record->handled[slot])continue;
            if(record->dates[slot].year!=frame.current_date.year)continue;
            if(record->dates[slot].month!=frame.current_date.month)continue;
            if(record->dates[slot].day!=frame.current_date.day)continue;
            (void)native_runtime_free(buffer);
            native_alarm_Dispatch.position=5u*(row-inactive)+slot;
            native_gui_event_backend_680B8(8);
            return 1;
        }
    }
    (void)native_runtime_free(buffer);
    return 0;
}
