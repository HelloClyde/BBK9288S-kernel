/* SPDX-License-Identifier: Apache-2.0
 * Private InitializeSearchRows ABI; not a public BDA API slot. */
#ifndef NATIVE_DICTIONARY_SEARCH_ROWS_H
#define NATIVE_DICTIONARY_SEARCH_ROWS_H
#include "fs_enumeration_abi.h"
#include "native_runtime.h"

typedef struct native_dictionary_search_row {
    char path[256];
} native_dictionary_search_row;

typedef struct native_dictionary_rows_workspace {
    struct ffblk found;
    char full_path[520];
} native_dictionary_rows_workspace;

_Static_assert(sizeof(native_dictionary_search_row)==256,"native row shift8");
_Static_assert(sizeof(struct ffblk)==544 && offsetof(struct ffblk,ff_name)==18,
    "native FindFirst output at SP, name at SP+18");
_Static_assert(offsetof(native_dictionary_rows_workspace,full_path)==0x220 &&
    sizeof(native_dictionary_rows_workspace)==0x428,"native local544+520 bytes");

/* Confirmed caller passes the nonzero 0x5A00 allocation in R6 and discards
 * R4. All normal outputs are rows and the volatile global count. */
void native_dictionary_InitializeSearchRows(void *storage);
#endif
