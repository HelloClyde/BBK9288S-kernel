/* SPDX-License-Identifier: Apache-2.0
 * The launcher publishes these ten bases and counts at startup. The
 * selector later replaces the dictionary base with the filtered RAM
 * list. Keep integer arithmetic for the original mask traversal. */
#ifndef NATIVE_LAUNCHER_ROW_LAYOUT_H
#define NATIVE_LAUNCHER_ROW_LAYOUT_H
#include "native_registry.h"
#define LAUNCH_ROW_BYTES ((unsigned)sizeof(native_app_record))
#define LAUNCH_ROW_TITLE ((unsigned)offsetof(native_app_record,title))
#define LAUNCH_ROW_ICON ((unsigned)offsetof(native_app_record,icon))
#define LAUNCH_BUILTIN(i) (0x21e75e0u+(i)*LAUNCH_ROW_BYTES)
#define LAUNCH_COURSE(i) (0x21e4150u+(i)*LAUNCH_ROW_BYTES)
enum {
    LAUNCH_DICTIONARY_ROWS=12, LAUNCH_MEDIA_ROWS=1, LAUNCH_TOOLS_ROWS=6,
    LAUNCH_MEDIA_FIRST=LAUNCH_DICTIONARY_ROWS,
    LAUNCH_TOOLS_FIRST=LAUNCH_MEDIA_FIRST+LAUNCH_MEDIA_ROWS,
    WRITING_ROWS=8, COURSE_ROWS=9
};
_Static_assert(LAUNCH_BUILTIN(LAUNCH_MEDIA_FIRST)==0x21e8600u &&
               LAUNCH_BUILTIN(LAUNCH_TOOLS_FIRST)==0x21e8758u &&
               LAUNCH_BUILTIN(LAUNCH_TOOLS_FIRST+LAUNCH_TOOLS_ROWS)==0x21e8f68u,
               "media, tools and end of registry");
_Static_assert(LAUNCH_COURSE(WRITING_ROWS)==0x21e4c10u &&
               LAUNCH_COURSE(WRITING_ROWS+COURSE_ROWS)==0x21e5828u,"course records");
#endif
