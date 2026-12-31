/* SPDX-License-Identifier: Apache-2.0
 * Original 02049FE6..0204A084, ordinary C draft; not product-selected.
 * The original has no row-count/path-length bound. Preserve that behavior;
 * see STATIC-PROOF.json for the safe caller domain and untested bad domains. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_search_rows.h"

#define ROW_COUNT (*(volatile unsigned *)BBK_DICT_ROWS_ADDR(search_row_count))
#define ROWS_FN(n) __attribute__((used,noinline,section(".c_" #n)))

ROWS_FN(native_dictionary_InitializeSearchRows)
void native_dictionary_InitializeSearchRows(void *storage)
{
    native_dictionary_rows_workspace work;
    (void)native_runtime_memcpy((unsigned)work.full_path,BBK_DICT_ERRORS_ROM(directory),23);
    (void)native_runtime_memset((unsigned)(work.full_path+23),0,497);

    if(native_fs_findfirst((const char *)BBK_DICT_ERRORS_ROM(wildcard),0x20u,&work.found)==-1){
        ROW_COUNT=0;
        return;
    }

    do{
        (void)native_runtime_strcpy((unsigned)(work.full_path+22),
            (unsigned)work.found.ff_name);
        unsigned index=ROW_COUNT;
        (void)native_runtime_strcpy((unsigned)storage+(index<<8),
            (unsigned)work.full_path);
        ROW_COUNT=ROW_COUNT+1u;
    }while(native_fs_findnext(&work.found)!=-1);

    (void)native_fs_findclose(&work.found);
}
