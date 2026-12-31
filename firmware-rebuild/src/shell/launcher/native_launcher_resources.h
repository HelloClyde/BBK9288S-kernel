/* SPDX-License-Identifier: Apache-2.0
 * Launcher ROM is fixed in all layouts. Each use names a record member.
 * The application data builder compiles these same record declarations
 * and checks every offset against the unmodified resource bank.
 */
#ifndef NATIVE_LAUNCHER_RESOURCES_H
#define NATIVE_LAUNCHER_RESOURCES_H
#include <stddef.h>
struct GuiBank_launcher_controls {
unsigned char listbox[8];
unsigned char listbox3[12];
};
_Static_assert(sizeof(struct GuiBank_launcher_controls)==20,"GuiBank_launcher_controls span");
#define LIST_CLASS(member) ((unsigned)&native_app_rom_launcher_controls + offsetof(struct GuiBank_launcher_controls, member))

struct GuiBank_launcher_files {
unsigned char search[20];
unsigned char listen[8];
unsigned char memorize[8];
unsigned char read[8];
unsigned char write[8];
unsigned char composition[8];
unsigned char writer[16];
unsigned char translate[8];
unsigned char dictionary[8];
unsigned char course[8];
unsigned char huanggang[8];
unsigned char course_file[16];
unsigned char grammar[8];
unsigned char leisure[8];
unsigned char game[8];
unsigned char tools[8];
unsigned char module[8];
unsigned char limit[28];
unsigned char program_dir[16];
unsigned char time_reset[16];
unsigned char warning[12];
unsigned char decimal[4];
unsigned char before[12];
unsigned char after[12];
unsigned char root[4];
unsigned char desktop[8];
unsigned char clock[4];
unsigned char colon[4];
unsigned char blank[8];
unsigned char pm[8];
unsigned char am[8];
};
_Static_assert(sizeof(struct GuiBank_launcher_files)==308,"GuiBank_launcher_files span");
#define LAUNCH_TEXT(member) ((unsigned)&native_app_rom_launcher_files + offsetof(struct GuiBank_launcher_files, member))

struct GuiBank_status_labels {
unsigned char statusbar[12];
unsigned char music_volume[16];
unsigned char word_volume[16];
unsigned char percent[4];
unsigned char denied[16];
unsigned char shutdown[12];
};
_Static_assert(sizeof(struct GuiBank_status_labels)==76,"GuiBank_status_labels span");
#define STATUS_TEXT(member) ((unsigned)&native_app_rom_status_labels + offsetof(struct GuiBank_status_labels, member))

struct GuiBank_start_labels {
unsigned char empty[4];
unsigned char font[4];
unsigned char read[4];
unsigned char exe[4];
unsigned char usb_open[12];
unsigned char date[16];
unsigned char pm[20];
unsigned char am[20];
unsigned char time[16];
unsigned char model[16];
unsigned char daily_tip[12];
unsigned char waiting[16];
unsigned char exit_hint[24];
unsigned char connected[16];
unsigned char input_disabled[24];
};
_Static_assert(sizeof(struct GuiBank_start_labels)==208,"GuiBank_start_labels span");
#define START_TEXT(member) ((unsigned)&native_app_rom_start_labels + offsetof(struct GuiBank_start_labels, member))

extern const struct GuiBank_launcher_controls native_app_rom_launcher_controls;
extern const struct GuiBank_launcher_files native_app_rom_launcher_files;
extern const struct GuiBank_status_labels native_app_rom_status_labels;
extern const struct GuiBank_start_labels native_app_rom_start_labels;
#endif
