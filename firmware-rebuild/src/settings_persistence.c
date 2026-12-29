/* SPDX-License-Identifier: Apache-2.0
 * Actual FS calls execute. Range validation is not a checksum. Short reads,
 * default fallback, ignored ensure/close results and write counts stay exact.
 */
#include "native_retained_ram.h"
#include "settings_persistence_abi.h"

FN(native_settings_EnsureFile)
unsigned native_settings_EnsureFile(void)
{
    if(!native_fs_access(native_settings_RecordPath,0))return 1;
    if(native_fs_access((const char *)native_app_rom_account_window.directory,0))native_fs_mkdir((const char *)native_app_rom_account_window.directory);
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.write_mode);
    if(!file)return 0;
    unsigned char record[28] __attribute__((aligned(4)));
    native_runtime_memcpy((unsigned)record,(unsigned)&native_app_rom_settings_defaults.initial,28);
    native_fs_fseek(file,0,0);
    unsigned wrote=native_fs_fwrite(record,1,28,file);
    native_fs_fclose(file);
    return wrote!=0;
}

FN(native_settings_ValidateRecord)
unsigned native_settings_ValidateRecord(unsigned record)
{
    const volatile settings_record28 *maximum=&native_app_rom_settings_defaults.limits;
    if(U8(record+20)>maximum->browse)return 0;
    if(!U8(record+22)||U8(record+22)>maximum->auto_backlight)return 0;
    if(!U8(record+21)||U8(record+21)>maximum->auto_power)return 0;
    if(U8(record)>maximum->backlight)return 0;
    if(U8(record+2)>maximum->brightness)return 0;
    if(U8(record+1)>maximum->opaque1)return 0;
    if(U32(record+12)>1)return 0;
    if(U32(record+8)>1)return 0;
    if(U32(record+4)>1)return 0;
    if(U8(record+17)>maximum->secondary_volume)return 0;
    if(U8(record+16)>maximum->primary_volume)return 0;
    if(U8(record+23)<=19||U8(record+23)>maximum->handwrite)return 0;
    return U8(record+24)<=maximum->language;
}

FN(native_settings_ReadRecord)
unsigned native_settings_ReadRecord(unsigned destination)
{
    if(!native_settings_EnsureFile())return 0;
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.read_mode);
    if(!file){native_runtime_memcpy(destination,(unsigned)&native_app_rom_settings_defaults.initial,28);return 0;}
    unsigned read=native_fs_fread((void*)destination,1,28,file);
    native_fs_fclose(file);
    if(!native_settings_ValidateRecord(destination))native_runtime_memcpy(destination,(unsigned)&native_app_rom_settings_defaults.initial,28);
    return read==28;
}

FN(native_settings_WriteRecord)
unsigned native_settings_WriteRecord(unsigned record)
{
    if(!native_settings_EnsureFile())return 0;
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.write_mode);
    if(!file)return 0;
    native_fs_fseek(file,0,0);
    unsigned wrote=native_fs_fwrite((const void*)record,1,28,file);
    native_fs_fclose(file);
    if(wrote==28)return 1;
    native_gui_MessageBox(0,(const signed char*)native_app_rom_account_window.save_error,
                         (const signed char*)native_app_rom_preferences_labels.empty,0x100000);
    return 0;
}

FN(native_settings_WriteDefaultRecord)
unsigned native_settings_WriteDefaultRecord(void)
{return native_settings_WriteRecord((unsigned)&native_app_rom_settings_defaults.initial);}

FN(native_settings_LoadSettings)
unsigned native_settings_LoadSettings(void)
{
    unsigned record=(unsigned)&native_settings_Record;
    native_settings_ReadRecord(record);
    native_settings_SetBacklight(U8(record),0);
    unsigned calibration=BBK_RETAINED.backlight_calibration;
    native_settings_BrightnessCalibration[0]=(unsigned char)calibration;
    native_settings_BrightnessCalibration[1]=(unsigned char)(calibration-21u);
    native_settings_BrightnessCalibration[2]=(unsigned char)(calibration+21u);
    native_settings_SetPrimaryEnabled(U32(record+4),0);
    native_settings_SetSecondaryEnabled(U32(record+8),0);
    native_settings_SetPrimaryVolume(U8(record+16),0);
    native_settings_SetSecondaryVolume(U8(record+17),0);
    native_settings_SetBrowse(U8(record+20),0);
    native_settings_SetAutoPower(U8(record+21),0);
    native_settings_SetAutoBacklight(U8(record+22),0);
    native_settings_SetKeyTone(U32(record+12),0);
    return 1;
}

/* Original NOLOAD state. Startup and runtime writes remain explicit. */
__attribute__((used,aligned(4),section(".bss.native_settings_Record")))
__typeof__(native_settings_Record) native_settings_Record;
_Static_assert(sizeof(native_settings_Record)==28,"native_settings_Record extent");
__attribute__((used,aligned(4),section(".bss.native_settings_BrightnessCalibration")))
__typeof__(native_settings_BrightnessCalibration) native_settings_BrightnessCalibration;
_Static_assert(sizeof(native_settings_BrightnessCalibration)==3,"native_settings_BrightnessCalibration extent");
