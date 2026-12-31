/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_PERSISTENCE_ABI_H
#define SETTINGS_PERSISTENCE_ABI_H
#include "settings_config_abi.h"
#include "native_runtime.h"
int native_fs_access(const char*,int);
#include "native_settings_record.h"
#include "native_settings_resources.h"
#include "native_settings_text.h"
#include "native_preferences_rom.h"

extern const struct GuiBank_settings_defaults native_app_rom_settings_defaults;
extern const struct GuiBank_account_window native_app_rom_account_window;
extern const struct GuiBank_preferences_labels native_app_rom_preferences_labels;
_Static_assert(offsetof(struct GuiBank_preferences_labels,empty)==0x1940,"empty caption field");
/* Section-relative field also checked against the emitted ELF map. */
extern const char native_settings_RecordPath[];
_Static_assert(offsetof(struct GuiBank_account_window,record_path)==8 &&
               offsetof(struct GuiBank_account_window,directory)==32 &&
               offsetof(struct GuiBank_account_window,write_mode)==40 &&
               offsetof(struct GuiBank_account_window,read_mode)==44 &&
               offsetof(struct GuiBank_account_window,save_error)==48,"settings record strings");
unsigned native_settings_WriteDefaultRecord(void),native_settings_LoadSettings(void);
unsigned native_settings_SetPrimaryEnabled(unsigned,unsigned),native_settings_GetPrimaryEnabled(void);
unsigned native_settings_SetSecondaryEnabled(unsigned,unsigned),native_settings_GetSecondaryEnabled(void);
#endif
