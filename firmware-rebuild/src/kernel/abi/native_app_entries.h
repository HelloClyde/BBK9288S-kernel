/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_APP_ENTRIES_H
#define NATIVE_APP_ENTRIES_H
#include "native_registry.h"

/* Keep the int(int) AppEntry separate from the no-argument TimeSetup API. */
extern int native_longman_contemporary(int);
extern int native_longman_bilingual(int);
extern int native_longman_100k(int);
extern int native_new_english_chinese(int);
extern int native_modern_chinese(int);
extern int native_idiom_dictionary(int);
extern int native_phrase_dictionary(int);
extern int native_new_words(int);
extern int native_modern_chinese_english(int);
extern int native_classical_chinese(int);
extern int native_search_engine(int);
extern int native_download_dictionary(int);
extern int native_mp3(int);
extern int native_settings_RunMain(int);
extern int native_user_manager(int);
extern int native_resource_manager(int);
extern int native_time_settings(int);
extern int native_usb_disk(int);
extern int native_format(int);
extern int native_diagnostic_Run(int);

extern const native_app_record native_builtin_apps[19];
extern const native_app_record native_course_apps[17];
#endif
