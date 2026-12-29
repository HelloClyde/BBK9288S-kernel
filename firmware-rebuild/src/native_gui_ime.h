/* SPDX-License-Identifier: Apache-2.0 - IME SDK interfaces and verified ABI. */
#ifndef NATIVE_GUI_IME_H
#define NATIVE_GUI_IME_H
/* A pointer-only forward declaration uses the same tagged genuine SDK type.
 * The real SDK layout is checked when compiling the full product TU. */
typedef struct T_GUI_Rect T_GUI_Rect;
void native_gui_InitIme(void);
unsigned native_gui_OpenImeWindow(int);
void native_gui_SetCurIme(int);
int native_gui_GetCurIme(void);
void native_gui_SetImeFilter(int);
int native_gui_GetImeFilter(void);
void native_gui_GetImeWindowRect(T_GUI_Rect*);
void native_gui_messagebox_CloseIME(void);
int native_launcher_restore_input(void);
/* These private names describe observed storage/arguments; no guessed PEN
 * API semantics or dynamic library ABI is implied. */
void native_pen_ResetState(void);
void native_pen_SetWord5fb8(int);
void native_pen_SetWord5fbc(int);
void native_pen_AppendFourWords(int,int,int,int);
/* A full raw word is accepted and explicitly narrowed in the callee, exactly
 * like its native ld.uh. This also avoids relying on a caller extension rule. */
int native_pen_ContextSetWord1648(unsigned,volatile void*);
void native_pen_SetWord5fc0(int);
int native_gui_ime_MainProc(int,int,unsigned,unsigned);
unsigned native_gui_ime_CreateMain(int);
int native_gui_ime_LoadDefaultPen(void);
unsigned native_gui_ime_GetConstructionResult(void);
unsigned native_gui_ime_ReadCharacterTable(unsigned);
int native_gui_ime_CopyCharacters(unsigned,unsigned char,unsigned);
void native_gui_ime_PaintKey(unsigned,int,int,unsigned char);
unsigned native_gui_ime_FindPinyin(unsigned,unsigned);
unsigned native_gui_ime_FindWubi(unsigned,unsigned);
unsigned native_gui_ime_FindBihua(unsigned,unsigned);
unsigned native_gui_ime_FindRelated(unsigned short,unsigned);
unsigned char native_gui_ime_PinyinCount(unsigned short);
unsigned char native_gui_ime_BihuaCount(unsigned short);
unsigned char native_gui_ime_RelatedCount(unsigned short);
int native_gui_ime_ResetCharacterPage(void);
unsigned native_gui_ime_FindCurrent(unsigned char);
int native_gui_ime_UpdateCharacterPage(void);
unsigned char native_gui_ime_TranslatePoint(unsigned short,unsigned short);
int native_gui_ime_AdjustY(unsigned,unsigned short*);
int native_gui_ime_DrawKeyboard(int);
void native_gui_ime_PaintPage(unsigned);
int native_gui_ime_MouseHook(int,int,unsigned,unsigned);
unsigned native_pen_CaptureAndRecognize(void);
unsigned native_gui_ime_CreateSelector(int);
int native_gui_ime_SelectorProc(int,int,unsigned,unsigned);
#include "native_gui_window_lifecycle_api.h"
#include "native_gui_text_byte_boundary.h"
#endif
