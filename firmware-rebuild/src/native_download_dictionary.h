/* SPDX-License-Identifier: Apache-2.0 - stock download-list application. */
#ifndef NATIVE_DOWNLOAD_DICTIONARY_H
#define NATIVE_DOWNLOAD_DICTIONARY_H
#include "native_launcher.h"
#include "native_launcher_flow.h"
#include "native_gui_control_text.h"
#include "native_gui_frames.h"
#include "native_gui_font_lifecycle.h"
#include "runtime_format_abi.h"
#include "fs_attributes_abi.h"
unsigned native_gui_DestroyControl(unsigned);
typedef struct {
    unsigned char filename[520],title[20];
    unsigned word_count,file_bytes;
} native_download_dictionary_record;
_Static_assert(sizeof(native_download_dictionary_record)==548 &&
    offsetof(native_download_dictionary_record,title)==520 &&
    offsetof(native_download_dictionary_record,word_count)==540 &&
    offsetof(native_download_dictionary_record,file_bytes)==544,"original EDT metadata548B");
int native_download_dictionary(int);
void native_download_dictionary_BuildMain(volatile native_gui_main_create*);
int native_download_dictionary_Proc(int,int,unsigned,unsigned);
int native_download_dictionary_Initialize(void);
int native_download_dictionary_Cleanup(void);
int native_download_dictionary_LoadList(int,int,unsigned);
int native_download_dictionary_SwapLeadingBytes(unsigned char*);
int native_download_dictionary_SwapHalfwords(unsigned char*);
/* These two common engine providers have the root dictionary owner. */
void native_dictionary_SetContextText(const char*);
int native_dictionary_OpenDownloaded(const char*,unsigned);
void native_gui_Help(int,unsigned char*);
#endif
