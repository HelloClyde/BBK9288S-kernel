/* SPDX-License-Identifier: Apache-2.0
 * ROM initializer for the launcher block copied to 0x02380744. Keep the
 * original gaps as separate fields. Words with no confirmed user retain
 * the local address in their name. The slider, images and loaded program
 * address are target words, not pointers in the build environment.
 */
#ifndef NATIVE_LAUNCHER_INITIAL_H
#define NATIVE_LAUNCHER_INITIAL_H
#include "native_launcher_programs.h"
struct BbkLauncherStartup {
    unsigned stop_audio_pending,return_home,shell_flag,home_flag;
    unsigned char saved_rows[10],pad75e[2];
    int mouse_hook;
    unsigned pending,backlight,word76c;
    unsigned icon770,battery_image;
    unsigned menu_shown,battery_blink,alternate_layout;
    int hook_state;
    short word788,overlay_visible,show_clock,word78e;
    unsigned program_active;
    unsigned writing,course,writing_first,course_first;
    unsigned disk_window,app_ready,wait_for_app,image_source;
    unsigned tip_images[17];
    unsigned initial_scan,tab_key_held,tab_preview;
    int tab_pressed;
    unsigned previous_window,status_key_held,word810,blink_phase;
    unsigned status_pointer_held,word81c;
    int normal_pressed,alternate_pressed;
    unsigned clock_dirty,word82c,word830;
    unsigned start_key_held,slider,start_pointer_held,music,start_pressed,volume_shown;
    unsigned load_base,clock_key_held,word854;
    unsigned tip_key_held,tip_pointer_held,tip_disabled;
    int tip_pressed;
    unsigned panel_timer_id;
    unsigned char panel_connected,pad86d[3];
    unsigned panel_restore_input;
    int word874,word878;
    unsigned images[12];
    struct BbkLauncherPrograms programs;
};
#define BBK_LAUNCHER_INIT_ADDR 0x2380744u
#define BBK_LAUNCHER_FIELD(m) (BBK_LAUNCHER_INIT_ADDR+__builtin_offsetof(struct BbkLauncherStartup,m))
_Static_assert(sizeof(struct BbkLauncherStartup)==440,"launcher copy block");
_Static_assert(BBK_LAUNCHER_FIELD(stop_audio_pending)==0x2380744u,"launcher stop_audio_pending");
_Static_assert(BBK_LAUNCHER_FIELD(return_home)==0x2380748u,"launcher return_home");
_Static_assert(BBK_LAUNCHER_FIELD(shell_flag)==0x238074cu,"launcher shell_flag");
_Static_assert(BBK_LAUNCHER_FIELD(home_flag)==0x2380750u,"launcher home_flag");
_Static_assert(BBK_LAUNCHER_FIELD(saved_rows)==0x2380754u,"launcher saved_rows");
_Static_assert(BBK_LAUNCHER_FIELD(mouse_hook)==0x2380760u,"launcher mouse_hook");
_Static_assert(BBK_LAUNCHER_FIELD(pending)==0x2380764u,"launcher pending");
_Static_assert(BBK_LAUNCHER_FIELD(backlight)==0x2380768u,"launcher backlight");
_Static_assert(BBK_LAUNCHER_FIELD(battery_image)==0x2380774u,"launcher battery_image");
_Static_assert(BBK_LAUNCHER_FIELD(menu_shown)==0x2380778u,"launcher menu_shown");
_Static_assert(BBK_LAUNCHER_FIELD(battery_blink)==0x238077cu,"launcher battery_blink");
_Static_assert(BBK_LAUNCHER_FIELD(alternate_layout)==0x2380780u,"launcher alternate_layout");
_Static_assert(BBK_LAUNCHER_FIELD(overlay_visible)==0x238078au,"launcher overlay_visible");
_Static_assert(BBK_LAUNCHER_FIELD(show_clock)==0x238078cu,"launcher show_clock");
_Static_assert(BBK_LAUNCHER_FIELD(program_active)==0x2380790u,"launcher program_active");
_Static_assert(BBK_LAUNCHER_FIELD(writing)==0x2380794u,"launcher writing");
_Static_assert(BBK_LAUNCHER_FIELD(course_first)==0x23807a0u,"launcher course_first");
_Static_assert(BBK_LAUNCHER_FIELD(disk_window)==0x23807a4u,"launcher disk_window");
_Static_assert(BBK_LAUNCHER_FIELD(app_ready)==0x23807a8u,"launcher app_ready");
_Static_assert(BBK_LAUNCHER_FIELD(wait_for_app)==0x23807acu,"launcher wait_for_app");
_Static_assert(BBK_LAUNCHER_FIELD(image_source)==0x23807b0u,"launcher image_source");
_Static_assert(BBK_LAUNCHER_FIELD(tip_images)==0x23807b4u,"launcher tip_images");
_Static_assert(BBK_LAUNCHER_FIELD(initial_scan)==0x23807f8u,"launcher initial_scan");
_Static_assert(BBK_LAUNCHER_FIELD(tab_key_held)==0x23807fcu,"launcher tab_key_held");
_Static_assert(BBK_LAUNCHER_FIELD(tab_pressed)==0x2380804u,"launcher tab_pressed");
_Static_assert(BBK_LAUNCHER_FIELD(previous_window)==0x2380808u,"launcher previous_window");
_Static_assert(BBK_LAUNCHER_FIELD(blink_phase)==0x2380814u,"launcher blink_phase");
_Static_assert(BBK_LAUNCHER_FIELD(normal_pressed)==0x2380820u,"launcher normal_pressed");
_Static_assert(BBK_LAUNCHER_FIELD(clock_dirty)==0x2380828u,"launcher clock_dirty");
_Static_assert(BBK_LAUNCHER_FIELD(start_key_held)==0x2380834u,"launcher start_key_held");
_Static_assert(BBK_LAUNCHER_FIELD(slider)==0x2380838u,"launcher slider");
_Static_assert(BBK_LAUNCHER_FIELD(volume_shown)==0x2380848u,"launcher volume_shown");
_Static_assert(BBK_LAUNCHER_FIELD(load_base)==0x238084cu,"launcher load_base");
_Static_assert(BBK_LAUNCHER_FIELD(clock_key_held)==0x2380850u,"launcher clock_key_held");
_Static_assert(BBK_LAUNCHER_FIELD(tip_key_held)==0x2380858u,"launcher tip_key_held");
_Static_assert(BBK_LAUNCHER_FIELD(tip_pressed)==0x2380864u,"launcher tip_pressed");
_Static_assert(BBK_LAUNCHER_FIELD(panel_timer_id)==0x2380868u,"launcher panel_timer_id");
_Static_assert(BBK_LAUNCHER_FIELD(panel_connected)==0x238086cu,"launcher panel_connected");
_Static_assert(BBK_LAUNCHER_FIELD(panel_restore_input)==0x2380870u,"launcher panel_restore_input");
_Static_assert(BBK_LAUNCHER_FIELD(word874)==0x2380874u,"launcher word874");
_Static_assert(BBK_LAUNCHER_FIELD(word878)==0x2380878u,"launcher word878");
_Static_assert(BBK_LAUNCHER_FIELD(images)==0x238087cu,"launcher images");
_Static_assert(BBK_LAUNCHER_FIELD(programs)==0x23808acu,"launcher programs");
_Static_assert(BBK_LAUNCHER_FIELD(programs.counts)==0x23808d4u,"launcher programs.counts");
#endif
