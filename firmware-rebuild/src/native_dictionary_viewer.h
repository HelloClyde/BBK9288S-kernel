/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_VIEWER_H
#define NATIVE_DICTIONARY_VIEWER_H
#include "native_runtime.h"
#include "native_runtime_bytes.h"
#include "native_gui_message_calls.h"
unsigned native_dictionary_SourceCount(unsigned);
#include "native_dictionary_snapshot.h"
int native_dictionary_ShowMessage(const char *);
#include "native_dictionary_record.h"
typedef struct native_dictionary_viewer_frame {
    native_dictionary_viewer_record record;
    char entry_path[520];
    int mode;
    unsigned saved_line;
} native_dictionary_viewer_frame;
_Static_assert(sizeof(native_dictionary_viewer_frame)==1076 &&
 __builtin_offsetof(native_dictionary_viewer_frame,entry_path)==548 &&
 __builtin_offsetof(native_dictionary_viewer_frame,mode)==1068 &&
 __builtin_offsetof(native_dictionary_viewer_frame,saved_line)==1072,"original viewer local1076");
int native_dictionary_RunDetail(unsigned raw_row,int raw_mode);
int native_dictionary_DispatchViewer(unsigned raw_row,int raw_event);
unsigned native_dictionary_CaptureViewerRecord(volatile native_dictionary_viewer_record *,const char *,unsigned,unsigned);
unsigned native_dictionary_InitializeViewerState(void);
/* Explicit ordinary C migration of original89FC implicit-caller-SP body.
 * NOT an ABI-compatible replacement of that original no-register-argument
 * entry. Every original caller must migrate or a real boundary must exist
 * before89FC may be selected. No naked/ASM/old-body adapter is supplied. */
unsigned native_dictionary_RestoreViewerRecord(const native_dictionary_viewer_record *);
/* Viewer rendering and action dispatch. */
int native_dictionary_RenderPrimary(unsigned);
int native_dictionary_RenderAlternative(unsigned);
int native_dictionary_RenderVariant(unsigned,unsigned,unsigned);
int native_dictionary_RunRelatedList(unsigned,unsigned,unsigned);
int native_dictionary_ProcessTextActions(unsigned,unsigned,unsigned,unsigned,unsigned);
unsigned native_dictionary_ClassifyPath(const char *,unsigned);
int native_dictionary_ReadPrimaryText(unsigned,const char *,unsigned,unsigned char *);
int native_dictionary_FormatViewerCaption(unsigned,unsigned);
int native_dictionary_CollectAlternativeRows(unsigned *,unsigned);
int native_dictionary_ParseDecimal(const signed char *);
int native_dictionary_CollectRelatedRows(unsigned *,unsigned);
/* Typed dependencies, including the 0204f980 text viewer. */
int native_dictionary_RunTextModal(int,volatile void *);
unsigned native_dictionary_ChooseViewerAction(unsigned);
unsigned native_dictionary_ProcessSelectedTextWithState(const char *,unsigned,unsigned);
int native_dictionary_PlayPronunciation(unsigned,unsigned);
int native_dictionary_SetDesktopLayout(unsigned);
#endif
