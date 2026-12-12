/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_PERSISTENCE_ABI_H
#define SETTINGS_PERSISTENCE_ABI_H
#include "settings_config_abi.h"
#include "native_runtime.h"
int native_fs_access(const char*,int);
typedef struct settings_record28 {
    unsigned char backlight,opaque1,brightness,padding3;
    unsigned primary_enabled,secondary_enabled,key_tone;
    unsigned char primary_volume,secondary_volume,padding18,padding19;
    unsigned char browse,auto_power,auto_backlight,handwrite,language,padding25[3];
} settings_record28;
_Static_assert(sizeof(settings_record28)==28 && offsetof(settings_record28,primary_enabled)==4 && offsetof(settings_record28,secondary_enabled)==8 && offsetof(settings_record28,key_tone)==12,"native serialized words");
_Static_assert(offsetof(settings_record28,primary_volume)==16 && offsetof(settings_record28,browse)==20 && offsetof(settings_record28,language)==24,"native serialized bytes");
extern volatile settings_record28 native_settings_Record;
extern const volatile unsigned char native_settings_DefaultRecord[28],native_settings_MaximumRecord[28];
extern const char native_settings_RecordPath[],native_settings_DirectoryPath[],native_settings_WriteMode[],native_settings_ReadMode[];
extern const char native_settings_WriteFailureText[],native_settings_EmptyCaption[];
extern volatile unsigned char native_settings_CalibrationByte,native_settings_BrightnessCalibration[3];
unsigned native_settings_WriteDefaultRecord(void),native_settings_LoadSettings(void);
unsigned native_settings_SetPrimaryEnabled(unsigned,unsigned),native_settings_GetPrimaryEnabled(void);
unsigned native_settings_SetSecondaryEnabled(unsigned,unsigned),native_settings_GetSecondaryEnabled(void);
#endif
