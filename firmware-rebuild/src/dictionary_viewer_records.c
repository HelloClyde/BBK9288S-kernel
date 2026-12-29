/* SPDX-License-Identifier: Apache-2.0 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_viewer.h"
#define REC_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define RW(a) (*(volatile unsigned *)(a))
#define RH(a) (*(volatile unsigned short *)(a))
#define RB(a) (*(volatile unsigned char *)(a))
REC_FN(native_dictionary_CaptureViewerRecord)
unsigned native_dictionary_CaptureViewerRecord(volatile native_dictionary_viewer_record *r,
                                               const char *path,unsigned row,unsigned kind)
{
    r->kind=(unsigned char)kind;r->row532=row;
    r->line=RH(BBK_DICT_PAGE(first_line));r->count536=RW(BBK_DICT_ROWS_ADDR(entry_count));
    r->text524=RW(BBK_DICT_PAGE(selected));r->format528=RW(BBK_DICT_PAGE(selected_bytes));
    r->cursor544=RW(BBK_DICT_PAGE(cursor));
    return native_runtime_strcpy((unsigned)r->path,(unsigned)path);
}
/* Original source words read caller-frame fields through SP. This C helper
 * takes the actual record explicitly; no original ABI claim is made here. */
__attribute__((noinline))
unsigned native_dictionary_RestoreViewerRecord(const native_dictionary_viewer_record *r)
{
    RB(BBK_DICT_VIEW_ADDR(kind))=r->kind;RW(BBK_DICT_ROWS_ADDR(row))=r->row532;
    RH(BBK_DICT_PAGE(first_line))=r->line;RW(BBK_DICT_ROWS_ADDR(entry_count))=r->count536;
    RW(BBK_DICT_PAGE(selected))=r->text524;RW(BBK_DICT_PAGE(selected_bytes))=r->format528;
    RW(BBK_DICT_PAGE(cursor))=r->cursor544;
    return native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),(unsigned)r->path);
}
REC_FN(native_dictionary_InitializeViewerState)
unsigned native_dictionary_InitializeViewerState(void)
{
    RH(BBK_DICT_PAGE(left))=0;RH(BBK_DICT_PAGE(top))=0;
    RH(BBK_DICT_PAGE(width))=(unsigned short)((unsigned)RH(BBK_SCREEN_WIDTH_ADDR)-1u);
    RH(BBK_DICT_PAGE(height))=(unsigned short)((unsigned)RH(BBK_SCREEN_HEIGHT_ADDR)-21u);
    RH(BBK_DICT_PAGE(first_line))=0;
    RB(BBK_DICT_PAGE(selection_enabled))=RB(BBK_DICT_MENU_ADDR(expanded))==1u?0:1;
    RW(BBK_DICT_PAGE(text))=RW(BBK_DICT_VIEW_ADDR(text_buffer));RW(BBK_DICT_PAGE(selected_bytes))=0;
    RB(BBK_DICT_PAGE(open_result))=RB(BBK_DICT_ROWS_ADDR(open_result));
    /* Ordinary data object at2205430 starts01,00; its full format-reader
     * extent remains OPEN. Do not guess a string/font or copy neighbours. */
    RW(BBK_DICT_PAGE(symbol_table))=BBK_DICT_CONFIG_ROM(symbols[0]);RW(BBK_DICT_PAGE(cursor))=0;
    return native_runtime_memset(BBK_DICT_PAGE(caption),0,20);
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_menu_hits")))
__typeof__(native_dictionary_menu_hits) native_dictionary_menu_hits;
_Static_assert(sizeof(native_dictionary_menu_hits)==112,"native_dictionary_menu_hits extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_delete_hit")))
__typeof__(native_dictionary_delete_hit) native_dictionary_delete_hit;
_Static_assert(sizeof(native_dictionary_delete_hit)==16,"native_dictionary_delete_hit extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_source_control")))
__typeof__(native_dictionary_source_control) native_dictionary_source_control;
_Static_assert(sizeof(native_dictionary_source_control)==20,"native_dictionary_source_control extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_collection_control")))
__typeof__(native_dictionary_collection_control) native_dictionary_collection_control;
_Static_assert(sizeof(native_dictionary_collection_control)==20,"native_dictionary_collection_control extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_view_sources")))
__typeof__(native_dictionary_view_sources) native_dictionary_view_sources;
_Static_assert(sizeof(native_dictionary_view_sources)==8,"native_dictionary_view_sources extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_page")))
__typeof__(native_dictionary_page) native_dictionary_page;
_Static_assert(sizeof(native_dictionary_page)==50640,"native_dictionary_page extent");
