/* SPDX-License-Identifier: Apache-2.0
 * Each category has 30 physical records. The writing and course packages
 * each supply several logical rows sharing a single file at the last row.
 */
#ifndef NATIVE_LAUNCHER_CATALOG_H
#define NATIVE_LAUNCHER_CATALOG_H
#include "native_launcher.h"
enum { LAUNCHER_CATEGORIES=10, LAUNCHER_ROWS=30 };
typedef launcher_download LauncherRows[LAUNCHER_ROWS];
typedef struct {
    unsigned writing,course,writing_first,course_first;
} LauncherCourseSlots;
extern volatile LauncherRows native_launcher_download_rows[LAUNCHER_CATEGORIES];
extern volatile unsigned native_launcher_download_counts[LAUNCHER_CATEGORIES];
extern volatile native_app_record native_launcher_filtered_apps[LAUNCHER_ROWS];
extern volatile native_app_record native_launcher_pending_app;
extern volatile unsigned char native_launcher_request_index;
extern volatile unsigned native_launcher_request_category,native_launcher_request_path;
extern volatile LauncherCourseSlots native_launcher_course_slots;
_Static_assert(sizeof(native_launcher_download_rows)==246000 && sizeof(LauncherRows)==24600,
               "download table extent");
_Static_assert(sizeof(native_launcher_download_counts)==40 && sizeof(native_launcher_filtered_apps)==10320,
               "launcher capacities");
_Static_assert(offsetof(launcher_download,filename)==32 && sizeof(LauncherCourseSlots)==16 &&
               offsetof(LauncherCourseSlots,writing_first)==8,"course row layout");
/* Use byte addresses for the original row transfers. In particular an
 * 80-byte title field may extend into the following filename, so using
 * a pointer confined to title[32] would be incorrect here. */
static inline unsigned launcher_download_addr(unsigned category,unsigned row)
{
    return L_ADDR(native_launcher_download_rows)+category*sizeof(LauncherRows)+row*sizeof(launcher_download);
}
static inline unsigned launcher_count_addr(unsigned category)
{
    return L_ADDR(native_launcher_download_counts)+category*sizeof(unsigned);
}
#endif
