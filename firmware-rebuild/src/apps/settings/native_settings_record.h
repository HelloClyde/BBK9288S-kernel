/* SPDX-License-Identifier: Apache-2.0
 * Existing system-state offsets. Keep all accesses volatile. */
#ifndef NATIVE_SETTINGS_RECORD_H
#define NATIVE_SETTINGS_RECORD_H
#include <stddef.h>
typedef struct settings_record28 {
    unsigned char backlight,opaque1,brightness,padding3;
    unsigned primary_enabled,secondary_enabled,key_tone;
    unsigned char primary_volume,secondary_volume,padding18,padding19;
    unsigned char browse,auto_power,auto_backlight,handwrite,language,padding25[3];
} settings_record28;
_Static_assert(sizeof(settings_record28)==28 && offsetof(settings_record28,primary_enabled)==4 && offsetof(settings_record28,secondary_enabled)==8 && offsetof(settings_record28,key_tone)==12,"native serialized words");
_Static_assert(offsetof(settings_record28,primary_volume)==16 && offsetof(settings_record28,browse)==20 && offsetof(settings_record28,language)==24,"native serialized bytes");
extern volatile settings_record28 native_settings_Record;
extern volatile unsigned char native_settings_BrightnessCalibration[3];
/* Typed fixed views for the few C33 sequences where symbol materialization
 * changes the instruction stream. The NOLOAD owners continue to be Record and
 * BrightnessCalibration. All field offsets are asserted below. */
#define NATIVE_SETTINGS_AT (*(volatile settings_record28 *)0x022f8554u)
#define NATIVE_CALIBRATION_AT (*(volatile unsigned char (*)[3])0x022f863cu)
_Static_assert(offsetof(settings_record28,backlight)==0,"backlight field");
_Static_assert(offsetof(settings_record28,brightness)==2,"brightness field");
_Static_assert(offsetof(settings_record28,primary_enabled)==4,"primary_enabled field");
_Static_assert(offsetof(settings_record28,secondary_enabled)==8,"secondary_enabled field");
_Static_assert(offsetof(settings_record28,key_tone)==12,"key_tone field");
_Static_assert(offsetof(settings_record28,primary_volume)==16,"primary_volume field");
_Static_assert(offsetof(settings_record28,secondary_volume)==17,"secondary_volume field");
_Static_assert(offsetof(settings_record28,browse)==20,"browse field");
_Static_assert(offsetof(settings_record28,auto_power)==21,"auto_power field");
_Static_assert(offsetof(settings_record28,auto_backlight)==22,"auto_backlight field");
_Static_assert(offsetof(settings_record28,handwrite)==23,"handwrite field");
_Static_assert(offsetof(settings_record28,language)==24,"language field");
#endif
