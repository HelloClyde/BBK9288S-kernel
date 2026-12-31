/* SPDX-License-Identifier: Apache-2.0
 * Separate full-word flags. Hiding the launcher updates app_ready and
 * home_flag together. Later menu actions can update app_ready alone.
 * Status-window creation clears image_source after the timer check.
 * Program dispatch later writes 1 (ROM), 2 (loaded program), then 0.
 */
#ifndef NATIVE_LAUNCHER_STATE_H
#define NATIVE_LAUNCHER_STATE_H
extern volatile unsigned native_launcher_stop_audio_pending;
extern volatile unsigned native_launcher_shell_flag;
extern volatile unsigned native_launcher_home_flag;
extern volatile unsigned native_launcher_program_active;
extern volatile unsigned native_launcher_app_ready;
extern volatile unsigned native_launcher_wait_for_app;
extern volatile unsigned native_launcher_image_source;
extern volatile unsigned native_launcher_skin_descriptor;
#endif
