/* SPDX-License-Identifier: Apache-2.0
 * Builtin resource-file access refresh and cache lifecycle. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_cache_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_launcher_resource_access.h"
#include "native_runtime.h"
#include "fs_mutation_abi.h"
#include "fs_read_queries_abi.h"
#include "fs_attributes_abi.h"
#define ACCESS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define ACCESS_WORD(a) (*(volatile unsigned*)(unsigned)(a))
#define ACCESS_BYTE(a) (*(volatile unsigned char*)(unsigned)(a))
/* The ten immutable masks avoid target-backend variable-rotate folding. */
static const unsigned resource_bits[BBK_BUILTIN_DICT_COUNT]={1,2,4,8,16,32,64,128,256,512};
ACCESS_FN(native_launcher_RefreshBuiltinAccess)
unsigned native_launcher_RefreshBuiltinAccess(void)
{
    unsigned mask=0;unsigned char header[128];
    for(unsigned index=0;index<BBK_BUILTIN_DICT_COUNT;++index){
        struct u_FAT_FILE *file=native_fs_fopen((const char*)ACCESS_WORD(BBK_DICT_CATALOG_ADDR(source_paths)+index*4u),(const char*)BBK_DICT_ERRORS_ROM(binary_mode));
        if(file){
            native_fs_abs_read(header,0,128,file);
            if(!native_runtime_strcmp((unsigned)header+28,ACCESS_WORD(BBK_DICT_NAMES_ADDR+index*4u)))
                mask|=((const volatile unsigned*)resource_bits)[index];
            native_fs_fclose(file);
        }
    }
    mask|=0xc00;ACCESS_WORD(BBK_DICT_MENU_ADDR(installed))=mask;
    ACCESS_BYTE(BBK_DICT_MENU_ADDR(missing))=native_fs_access((const char*)BBK_DICT_ERRORS_ROM(font_path),0)==-1?1:0;
    native_launcher_ClearAllResourceCaches();return mask;
}
ACCESS_FN(native_launcher_ClearAllResourceCaches)
void native_launcher_ClearAllResourceCaches(void)
{
    native_launcher_ClearResourceCache0();native_launcher_ClearResourceCache1();
    native_launcher_ClearResourceCache2();native_launcher_ClearResourceCache3();
    native_launcher_ClearResourceCache4();native_launcher_ClearResourceCache5();
    native_launcher_ClearResourceCache6();native_launcher_ClearResourceCache7();
    native_launcher_ClearResourceCache8();native_launcher_ClearResourceCache9();
}
/* Each original body performs exactly these six ordinary memset calls. */
#define CLEAR_CACHE_FIELD(n,field) \
    native_runtime_memset(BBK_DICT_CACHE(n,field),0,BBK_DICT_CACHE_BYTES(field))
#define CLEAR_RESOURCE_CACHE(name,n) \
 ACCESS_FN(name) void name(void){ \
    CLEAR_CACHE_FIELD(n,pair[0]);CLEAR_CACHE_FIELD(n,pair[1]); \
    CLEAR_CACHE_FIELD(n,table[0][0]);CLEAR_CACHE_FIELD(n,table[0][1]); \
    CLEAR_CACHE_FIELD(n,table[1][0]);CLEAR_CACHE_FIELD(n,table[1][1]); }
/* The original launcher visits providers in this exact order. */
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache0,5)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache1,6)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache2,9)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache3,8)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache4,0)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache5,1)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache6,2)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache7,7)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache8,4)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache9,3)

#undef CLEAR_RESOURCE_CACHE
#undef CLEAR_CACHE_FIELD
