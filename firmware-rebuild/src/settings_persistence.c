/* SPDX-License-Identifier: Apache-2.0
 * Actual FS calls execute. Range validation is not a checksum. Short reads,
 * default fallback, ignored ensure/close results and write counts stay exact.
 */
#include "native_retained_ram.h"
#include "settings_persistence_abi.h"

_Static_assert(offsetof(settings_record28,opaque1)==1 &&
               _Alignof(settings_record28)==4,"serialized settings layout");

FN(native_settings_EnsureFile)
unsigned native_settings_EnsureFile(void)
{
    if(!native_fs_access(native_settings_RecordPath,0))return 1;
    if(native_fs_access((const char *)native_app_rom_account_window.directory,0))native_fs_mkdir((const char *)native_app_rom_account_window.directory);
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.write_mode);
    if(!file)return 0;
    settings_record28 record;
    native_runtime_memcpy((unsigned)&record,(unsigned)&native_app_rom_settings_defaults.initial,sizeof(settings_record28));
    native_fs_fseek(file,0,0);
    unsigned wrote=native_fs_fwrite(&record,1,sizeof(settings_record28),file);
    native_fs_fclose(file);
    return wrote!=0;
}

#define SETTINGS_BYTE(address,field) U8((address)+offsetof(settings_record28,field))
#define SETTINGS_WORD(address,field) U32((address)+offsetof(settings_record28,field))
FN(native_settings_ValidateRecord)
unsigned native_settings_ValidateRecord(unsigned record)
{
    /* The ABI receives a serialized buffer, which may be a byte array.
     * Keep byte and word accesses explicit and repeat volatile reads. */
    const volatile settings_record28 *maximum=&native_app_rom_settings_defaults.limits;
    if(SETTINGS_BYTE(record,browse)>maximum->browse)return 0;
    if(!SETTINGS_BYTE(record,auto_backlight)||SETTINGS_BYTE(record,auto_backlight)>maximum->auto_backlight)return 0;
    if(!SETTINGS_BYTE(record,auto_power)||SETTINGS_BYTE(record,auto_power)>maximum->auto_power)return 0;
    if(SETTINGS_BYTE(record,backlight)>maximum->backlight)return 0;
    if(SETTINGS_BYTE(record,brightness)>maximum->brightness)return 0;
    if(SETTINGS_BYTE(record,opaque1)>maximum->opaque1)return 0;
    if(SETTINGS_WORD(record,key_tone)>1)return 0;
    if(SETTINGS_WORD(record,secondary_enabled)>1)return 0;
    if(SETTINGS_WORD(record,primary_enabled)>1)return 0;
    if(SETTINGS_BYTE(record,secondary_volume)>maximum->secondary_volume)return 0;
    if(SETTINGS_BYTE(record,primary_volume)>maximum->primary_volume)return 0;
    if(SETTINGS_BYTE(record,handwrite)<=19||SETTINGS_BYTE(record,handwrite)>maximum->handwrite)return 0;
    return SETTINGS_BYTE(record,language)<=maximum->language;
}

#undef SETTINGS_BYTE
#undef SETTINGS_WORD

FN(native_settings_ReadRecord)
unsigned native_settings_ReadRecord(unsigned destination)
{
    if(!native_settings_EnsureFile())return 0;
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.read_mode);
    if(!file){native_runtime_memcpy(destination,(unsigned)&native_app_rom_settings_defaults.initial,sizeof(settings_record28));return 0;}
    unsigned read=native_fs_fread((void*)destination,1,sizeof(settings_record28),file);
    native_fs_fclose(file);
    if(!native_settings_ValidateRecord(destination))native_runtime_memcpy(destination,(unsigned)&native_app_rom_settings_defaults.initial,sizeof(settings_record28));
    return read==sizeof(settings_record28);
}

FN(native_settings_WriteRecord)
unsigned native_settings_WriteRecord(unsigned record)
{
    if(!native_settings_EnsureFile())return 0;
    struct u_FAT_FILE *file=native_fs_fopen(native_settings_RecordPath,(const char *)native_app_rom_account_window.write_mode);
    if(!file)return 0;
    native_fs_fseek(file,0,0);
    unsigned wrote=native_fs_fwrite((const void*)record,1,sizeof(settings_record28),file);
    native_fs_fclose(file);
    if(wrote==sizeof(settings_record28))return 1;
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
    native_settings_ReadRecord((unsigned)&native_settings_Record);
    native_settings_SetBacklight(native_settings_Record.backlight,0);
    unsigned calibration=BBK_RETAINED.backlight_calibration;
    native_settings_BrightnessCalibration[0]=(unsigned char)calibration;
    native_settings_BrightnessCalibration[1]=(unsigned char)(calibration-21u);
    native_settings_BrightnessCalibration[2]=(unsigned char)(calibration+21u);
    native_settings_SetPrimaryEnabled(native_settings_Record.primary_enabled,0);
    native_settings_SetSecondaryEnabled(native_settings_Record.secondary_enabled,0);
    native_settings_SetPrimaryVolume(native_settings_Record.primary_volume,0);
    native_settings_SetSecondaryVolume(native_settings_Record.secondary_volume,0);
    native_settings_SetBrowse(native_settings_Record.browse,0);
    native_settings_SetAutoPower(native_settings_Record.auto_power,0);
    native_settings_SetAutoBacklight(native_settings_Record.auto_backlight,0);
    native_settings_SetKeyTone(native_settings_Record.key_tone,0);
    return 1;
}

/* Original NOLOAD state. Startup and runtime writes remain explicit. */
__attribute__((used,aligned(4),section(".bss.native_settings_Record")))
__typeof__(native_settings_Record) native_settings_Record;
_Static_assert(sizeof(native_settings_Record)==28,"native_settings_Record extent");
__attribute__((used,aligned(4),section(".bss.native_settings_BrightnessCalibration")))
__typeof__(native_settings_BrightnessCalibration) native_settings_BrightnessCalibration;
_Static_assert(sizeof(native_settings_BrightnessCalibration)==3,"native_settings_BrightnessCalibration extent");
