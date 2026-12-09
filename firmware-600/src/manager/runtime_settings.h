/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RUNTIME_SETTINGS_H
#define RUNTIME_SETTINGS_H
#include "fm_core.h"
#define BOOT_MUSIC_SECONDS 3u
enum { RS_USB_LIGHT=1,RS_DIRECTORY=2,RS_SORT=4,RS_PICTURE=8,RS_MUSIC=16,RS_ANIMATION=32 /* visual mode; RS_PICTURE enables either mode */ };
typedef struct {
 unsigned flags,sort,reverse,seconds;
 char directory[FM_PATH],picture[FM_PATH],music[FM_PATH];
 unsigned music_seconds;char animation[FM_PATH];
} rs_config;
void rs_defaults(rs_config*);
int rs_valid(const rs_config*);
/* 1: loaded/saved, 0: absent/invalid, -1: I/O failure. Never replace a
 * readable old slot after an unknown read error. On save, verify readback. */
int rs_load(const fm_fs*,rs_config*);
int rs_save(const fm_fs*,const rs_config*);
extern rs_config runtime_settings;
extern volatile unsigned runtime_usb_light;
int runtime_settings_load(void);
int runtime_settings_save(const rs_config*);
void runtime_remember(const char*,unsigned,unsigned);
unsigned runtime_settings_ui(unsigned,unsigned,unsigned,unsigned);
/* Borrowed font helpers for native dialogs and controls. */
void native_ui_caption(unsigned,unsigned,const char*,unsigned);
int native_ui_control_font(unsigned,unsigned);
void boot_media_start(void);
int boot_media_preview(const rs_config*);
int boot_picture_check(const fm_fs*,const char*,unsigned*,unsigned*);
int boot_animation_check(const fm_fs*,const char*);
int boot_music_start(const rs_config*);
void boot_music_stop(void);
int boot_music_check(const fm_fs*,const char*);
#endif
