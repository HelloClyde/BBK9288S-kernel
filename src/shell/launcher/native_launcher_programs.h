/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_PROGRAMS_H
#define NATIVE_LAUNCHER_PROGRAMS_H
/* The ten builtin record bases immediately precede their counts.
 * Startup publishes ROM words. Filtering category 5 changes just its
 * table word to point at the filtered RAM rows and updates its count. */
struct BbkLauncherPrograms {
    unsigned addresses[10];
    unsigned counts[10];
};
extern volatile struct BbkLauncherPrograms native_launcher_programs;
extern volatile unsigned char native_launcher_saved_rows[10];
extern volatile unsigned native_launcher_list_handle,native_launcher_initial_scan;
_Static_assert(sizeof(struct BbkLauncherPrograms)==80 &&
               __builtin_offsetof(struct BbkLauncherPrograms,counts)==40,"launcher program words");
#endif
