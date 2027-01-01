/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_DICTVIEW_H
#define NATIVE_DICTIONARY_DICTVIEW_H
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_textview.h"
#include "native_recovered_calls.h"

enum { DV_FONT=BBK_DICT_TEXT_RAM(dict_font), DV_REPOSITION=BBK_DICT_TEXT_RAM(reposition), DV_OWNER=BBK_DICT_HANDLES(control_owner) };
int native_gui_DefaultControlProc(int,int,unsigned,unsigned);
struct T_GUI_LogFont *native_gui_SelectFont(int,struct T_GUI_LogFont *);
#include "native_gui_window_calls.h"
unsigned native_launcher_shell_visible(void);
int native_dictionary_RunCollectionModal(int);
int native_dictionary_FindCollectionRow(unsigned,const char *);
int native_dictionary_FindInflectedRow(unsigned,const char *);

int native_dictionary_DictViewProc(int,int,unsigned,unsigned);
void native_dictionary_LayoutDictView(int,int,int *,int *);
void native_dictionary_PaintDictView(int,int);
int native_dictionary_OpenDictSelection(int,const char *,unsigned);
int native_dictionary_OpenDictSelection_body(int,const char *,unsigned,unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_DictViewProc),native_proc4),
               "DictView is an SDK control callback");
#endif
