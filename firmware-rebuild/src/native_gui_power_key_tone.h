/* SPDX-License-Identifier: Apache-2.0 - original private key tone path. */
#ifndef NATIVE_GUI_POWER_KEY_TONE_H
#define NATIVE_GUI_POWER_KEY_TONE_H
void native_gui_power_RequestKeyTone(unsigned raw_duration);
void native_gui_power_InitializeKeyTone(void);
/* Actual8332 call sets R6=lowU16. Complete82DC ignores that carrier. */
void native_gui_power_ConfigureKeyTone(unsigned ignored_duration);
void native_gui_power_StartKeyTone(void);
#endif
