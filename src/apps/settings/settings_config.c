/* SPDX-License-Identifier: Apache-2.0
 * The native 28-byte record and its validation, persistence and setters.
 * File and arithmetic calls resolve to actual existing C providers. */
#include "native_settings_text.h"
#include "native_settings_resources.h"
#include "native_settings_record.h"
#include "settings_config_abi.h"
#include "native_runtime.h"
#include "native_runtime_soft.h"
/* Exact SDK byte signatures. Volatile byte roundtrips retain native LD.UB
 * truncation even for a raw register caller that supplied high bits.
 * The six record-I/O/apply entries remain independently frozen. */
static unsigned bad_value(unsigned maximum)
{char text[32];native_format_sprintf_words((unsigned)text,BBK_SETTINGS_TEXT(range_error),maximum);return 0;}
static unsigned persist(unsigned flag)
{return flag?native_settings_WriteRecord((unsigned)&native_settings_Record):1;}

FN(native_settings_SetBacklight)
unsigned native_settings_SetBacklight(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(BBK_SETTINGS_LIMIT(backlight));
    if(value>maximum)return bad_value(maximum);
    native_settings_Record.backlight=value;return persist(save);
}
FN(native_settings_GetBacklight) unsigned char native_settings_GetBacklight(void){return native_settings_Record.backlight;}
FN(native_settings_ScaleBrightness)
unsigned native_settings_ScaleBrightness(unsigned value)
{
    int v=(signed char)value;unsigned f=native_soft_int_to_float(v);
    if(v<0)f=native_soft_float_add(f,0x43800000);
    f=native_soft_float_div(f,0x42700000);
    unsigned minimum=NATIVE_CALIBRATION_AT[1],difference=NATIVE_CALIBRATION_AT[2]-minimum;
    f=native_soft_float_mul(f,native_soft_int_to_float((int)difference));
    f=native_soft_float_add(f,native_soft_int_to_float((int)minimum));
    return (unsigned char)native_soft_float_to_int(f);
}
FN(native_settings_SetBrightness)
unsigned native_settings_SetBrightness(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(BBK_SETTINGS_LIMIT(brightness));
    if(value>maximum){bad_value(maximum);native_gui_SetBrightness(native_settings_ScaleBrightness(maximum));return 0;}
    native_settings_Record.brightness=value;
    native_gui_SetBrightness(native_settings_ScaleBrightness(value));
    return persist(save);
}
FN(native_settings_GetBrightness) unsigned char native_settings_GetBrightness(void){return native_settings_Record.brightness;}
FN(native_settings_SetPrimaryVolume)
unsigned native_settings_SetPrimaryVolume(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(BBK_SETTINGS_LIMIT(primary_volume));if(value>maximum)value=maximum;
    NATIVE_SETTINGS_AT.primary_enabled=value!=0;NATIVE_SETTINGS_AT.primary_volume=value;
    return persist(save);
}
FN(native_settings_GetPrimaryVolume) unsigned char native_settings_GetPrimaryVolume(void){return native_settings_Record.primary_volume;}
FN(native_settings_SetSecondaryVolume)
unsigned native_settings_SetSecondaryVolume(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(BBK_SETTINGS_LIMIT(secondary_volume));if(value>maximum)value=maximum;
    NATIVE_SETTINGS_AT.secondary_enabled=value!=0;NATIVE_SETTINGS_AT.secondary_volume=value;
    settings_backend_secondary_volume(value);return persist(save);
}
FN(native_settings_SecondaryVolumePercent)
unsigned char native_settings_SecondaryVolumePercent(void)
{
    unsigned maximum=U8(BBK_SETTINGS_LIMIT(secondary_volume));if(maximum==100)return native_settings_Record.secondary_volume;
    int value=(signed char)native_settings_Record.secondary_volume;
    unsigned long long f=native_soft_int_to_double(value);
    if(value<0)f=native_soft_double_add(f,0x4070000000000000ULL);
    f=native_soft_double_div(f,native_soft_int_to_double((int)U8(BBK_SETTINGS_LIMIT(secondary_volume))));
    volatile unsigned char result=(unsigned char)native_soft_double_to_int(native_soft_double_mul(f,0x4059000000000000ULL));
    return result;
}
FN(native_settings_SetKeyTone)
unsigned native_settings_SetKeyTone(unsigned value,unsigned save)
{native_settings_Record.key_tone=value;return persist(save);}
FN(native_settings_GetKeyTone) unsigned native_settings_GetKeyTone(void){return native_settings_Record.key_tone;}

#define BYTE_SETTING(setter,getter,member,nonzero) \
FN(setter) unsigned setter(unsigned char raw_value,unsigned save){ \
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;if((nonzero)&&!value)return 0; \
    unsigned maximum=U8(BBK_SETTINGS_LIMIT(member));if(value>maximum)return bad_value(maximum); \
    native_settings_Record.member=value;return persist(save); } \
FN(getter) unsigned char getter(void){return native_settings_Record.member;}
BYTE_SETTING(native_settings_SetBrowse,native_settings_GetBrowse,browse,0)
BYTE_SETTING(native_settings_SetAutoPower,native_settings_GetAutoPower,auto_power,1)
BYTE_SETTING(native_settings_SetAutoBacklight,native_settings_GetAutoBacklight,auto_backlight,1)
BYTE_SETTING(native_settings_SetHandwrite,native_settings_GetHandwrite,handwrite,0)
BYTE_SETTING(native_settings_SetLanguage,native_settings_GetLanguage,language,0)
