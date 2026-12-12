/* SPDX-License-Identifier: Apache-2.0 - tightly coupled record word setters. */
#include "settings_persistence_abi.h"
FN(native_settings_SetPrimaryEnabled)
unsigned native_settings_SetPrimaryEnabled(unsigned value,unsigned save)
{
    U32((unsigned)&native_settings_Record+4)=value;
    return save?native_settings_WriteRecord((unsigned)&native_settings_Record):1;
}
FN(native_settings_GetPrimaryEnabled)
unsigned native_settings_GetPrimaryEnabled(void){return U32((unsigned)&native_settings_Record+4);}
FN(native_settings_SetSecondaryEnabled)
unsigned native_settings_SetSecondaryEnabled(unsigned value,unsigned save)
{
    U32((unsigned)&native_settings_Record+8)=value;
    return save?native_settings_WriteRecord((unsigned)&native_settings_Record):1;
}
FN(native_settings_GetSecondaryEnabled)
unsigned native_settings_GetSecondaryEnabled(void){return U32((unsigned)&native_settings_Record+8);}
