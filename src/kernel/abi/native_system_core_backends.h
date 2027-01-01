/* Private original core contracts; no new SDK slot or numeric body import. */
#ifndef NATIVE_SYSTEM_CORE_BACKENDS_H
#define NATIVE_SYSTEM_CORE_BACKENDS_H
#include "native_calibration_api.h"
#include "native_ros_flag_calls.h"
#include "native_runtime.h"
#include "fs_read_queries_abi.h"
#include "time_settings_rtc_types.h"
#include "native_gui_system_actions.h"
#include "native_input_pixels.h"
#include "gui_event_internal.h"

__attribute__((noreturn)) void native_runtime_StopForever(void);
__attribute__((noreturn)) void native_runtime_ExitProcess(int status);
#include "native_boot_warning.h"
int native_launcher_CheckReviewReminder(void);

/* Exact already-C producer declarations, borrowed rather than redefined. */
void native_rtc_GetCurrDateTime(time_settings_rtc_time *,time_settings_rtc_date *);
unsigned native_backlight_get(void);
void native_launcher_backlight_notify(unsigned);

typedef struct native_review_date4 {
    unsigned short year;
    unsigned char month,day;
} native_review_date4;
typedef struct native_review_prefix1072 {
    unsigned char active,opaque1[3];
    native_review_date4 dates[5];
    unsigned handled[5];
    unsigned char opaque44[1028];
} native_review_prefix1072;
typedef struct native_review_frame1088 {
    native_review_prefix1072 prefix;
    time_settings_rtc_date current_date;
    unsigned short opaque1078;
    time_settings_rtc_time current_time;
} native_review_frame1088;
_Static_assert(sizeof(unsigned)==4&&sizeof(void*)==4,"original C33 words");
_Static_assert(sizeof(native_review_prefix1072)==0x430&&
 __builtin_offsetof(native_review_prefix1072,dates)==4&&
 __builtin_offsetof(native_review_prefix1072,handled)==24,"actual copied review prefix1072");
_Static_assert(sizeof(native_review_frame1088)==0x440&&
 __builtin_offsetof(native_review_frame1088,current_date)==0x430&&
 __builtin_offsetof(native_review_frame1088,current_time)==0x438,"real RTC output leases do not overlap prefix");
#endif
