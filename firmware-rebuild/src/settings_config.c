/* SPDX-License-Identifier: Apache-2.0
 * The native 28-byte record and its validation, persistence and setters.
 * File and arithmetic calls resolve to actual existing C providers. */
#include "settings_config_abi.h"
#include "native_runtime.h"
#include "native_runtime_soft.h"
/* Exact SDK byte signatures. Volatile byte roundtrips retain native LD.UB
 * truncation even for a raw register caller that supplied high bits.
 * The six record-I/O/apply entries remain independently frozen. */
static unsigned bad_value(unsigned maximum)
{char text[32];settings_backend_sprintf((unsigned)text,0x2217bf4,maximum);return 0;}
static unsigned persist(unsigned flag)
{return flag?native_settings_WriteRecord(0x22f8554):1;}

FN(native_settings_SetBacklight)
unsigned native_settings_SetBacklight(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(0x22109b8);
    if(value>maximum)return bad_value(maximum);
    U8(0x22f8554)=value;return persist(save);
}
FN(native_settings_GetBacklight) unsigned char native_settings_GetBacklight(void){return U8(0x22f8554);}
FN(native_settings_ScaleBrightness)
unsigned native_settings_ScaleBrightness(unsigned value)
{
    int v=(signed char)value;unsigned f=native_soft_int_to_float(v);
    if(v<0)f=native_soft_float_add(f,0x43800000);
    f=native_soft_float_div(f,0x42700000);
    unsigned minimum=U8(0x22f863d),difference=U8(0x22f863e)-minimum;
    f=native_soft_float_mul(f,native_soft_int_to_float((int)difference));
    f=native_soft_float_add(f,native_soft_int_to_float((int)minimum));
    return (unsigned char)native_soft_float_to_int(f);
}
FN(native_settings_SetBrightness)
unsigned native_settings_SetBrightness(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(0x22109ba);
    if(value>maximum){bad_value(maximum);settings_backend_brightness(native_settings_ScaleBrightness(maximum));return 0;}
    U8(0x22f8556)=value;
    settings_backend_brightness(native_settings_ScaleBrightness(value));
    return persist(save);
}
FN(native_settings_GetBrightness) unsigned char native_settings_GetBrightness(void){return U8(0x22f8556);}
FN(native_settings_SetPrimaryVolume)
unsigned native_settings_SetPrimaryVolume(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(0x22109c8);if(value>maximum)value=maximum;
    U32(0x22f8558)=value!=0;U8(0x22f8564)=value;
    return persist(save);
}
FN(native_settings_GetPrimaryVolume) unsigned char native_settings_GetPrimaryVolume(void){return U8(0x22f8564);}
FN(native_settings_SetSecondaryVolume)
unsigned native_settings_SetSecondaryVolume(unsigned char raw_value,unsigned save)
{
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;unsigned maximum=U8(0x22109c9);if(value>maximum)value=maximum;
    U32(0x22f855c)=value!=0;U8(0x22f8565)=value;
    settings_backend_secondary_volume(value);return persist(save);
}
FN(native_settings_SecondaryVolumePercent)
unsigned char native_settings_SecondaryVolumePercent(void)
{
    unsigned maximum=U8(0x22109c9);if(maximum==100)return U8(0x22f8565);
    int value=(signed char)U8(0x22f8565);
    unsigned long long f=native_soft_int_to_double(value);
    if(value<0)f=native_soft_double_add(f,0x4070000000000000ULL);
    f=native_soft_double_div(f,native_soft_int_to_double((int)U8(0x22109c9)));
    volatile unsigned char result=(unsigned char)native_soft_double_to_int(native_soft_double_mul(f,0x4059000000000000ULL));
    return result;
}
FN(native_settings_SetKeyTone)
unsigned native_settings_SetKeyTone(unsigned value,unsigned save)
{U32(0x22f8560)=value;return persist(save);}
FN(native_settings_GetKeyTone) unsigned native_settings_GetKeyTone(void){return U32(0x22f8560);}

#define BYTE_SETTING(setter,getter,address,limit,nonzero) \
FN(setter) unsigned setter(unsigned char raw_value,unsigned save){ \
    volatile unsigned char byte_value=raw_value;unsigned value=byte_value;if((nonzero)&&!value)return 0; \
    unsigned maximum=U8(limit);if(value>maximum)return bad_value(maximum); \
    U8(address)=value;return persist(save); } \
FN(getter) unsigned char getter(void){return U8(address);}
BYTE_SETTING(native_settings_SetBrowse,native_settings_GetBrowse,0x22f8568,0x22109cc,0)
BYTE_SETTING(native_settings_SetAutoPower,native_settings_GetAutoPower,0x22f8569,0x22109cd,1)
BYTE_SETTING(native_settings_SetAutoBacklight,native_settings_GetAutoBacklight,0x22f856a,0x22109ce,1)
BYTE_SETTING(native_settings_SetHandwrite,native_settings_GetHandwrite,0x22f856b,0x22109cf,0)
BYTE_SETTING(native_settings_SetLanguage,native_settings_GetLanguage,0x22f856c,0x22109d0,0)
