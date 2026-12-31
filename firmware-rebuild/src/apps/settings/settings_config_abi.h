/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_CONFIG_ABI_H
#define SETTINGS_CONFIG_ABI_H
#include "native_sprintf.h"
#include "system_settings_abi.h"
#include "native_gui_messagebox_api.h"
#include "native_lcd_brightness.h"
#include "native_audio_volume.h"
static inline void settings_backend_secondary_volume(unsigned value)
{native_audio_DriverSetVolume((int)value);}
unsigned native_settings_EnsureFile(void);
unsigned native_settings_ValidateRecord(unsigned);
unsigned native_settings_ReadRecord(unsigned);
unsigned native_settings_WriteRecord(unsigned);
unsigned native_settings_SetBacklight(unsigned char,unsigned);
unsigned char native_settings_GetBacklight(void);
unsigned native_settings_SetBrightness(unsigned char,unsigned);
unsigned char native_settings_GetBrightness(void);
unsigned native_settings_ScaleBrightness(unsigned);
unsigned native_settings_SetPrimaryVolume(unsigned char,unsigned);
unsigned char native_settings_GetPrimaryVolume(void);
unsigned native_settings_SetSecondaryVolume(unsigned char,unsigned);
unsigned char native_settings_SecondaryVolumePercent(void);
unsigned native_settings_SetKeyTone(unsigned,unsigned),native_settings_GetKeyTone(void);
unsigned native_settings_SetBrowse(unsigned char,unsigned);
unsigned char native_settings_GetBrowse(void);
unsigned native_settings_SetAutoPower(unsigned char,unsigned);
unsigned char native_settings_GetAutoPower(void);
unsigned native_settings_SetAutoBacklight(unsigned char,unsigned);
unsigned char native_settings_GetAutoBacklight(void);
unsigned native_settings_SetHandwrite(unsigned char,unsigned);
unsigned char native_settings_GetHandwrite(void);
unsigned native_settings_SetLanguage(unsigned char,unsigned);
unsigned char native_settings_GetLanguage(void);
#endif
