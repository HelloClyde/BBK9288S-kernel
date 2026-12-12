/* SPDX-License-Identifier: Apache-2.0
 * Builtin resource-file access refresh and cache lifecycle. */
#include "native_launcher_resource_access.h"
#include "native_runtime.h"
#include "fs_mutation_abi.h"
#include "fs_read_queries_abi.h"
#include "fs_attributes_abi.h"
#define ACCESS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define ACCESS_WORD(a) (*(volatile unsigned*)(unsigned)(a))
#define ACCESS_BYTE(a) (*(volatile unsigned char*)(unsigned)(a))
/* The ten immutable masks avoid target-backend variable-rotate folding. */
static const unsigned resource_bits[10]={1,2,4,8,16,32,64,128,256,512};
ACCESS_FN(native_launcher_RefreshBuiltinAccess)
unsigned native_launcher_RefreshBuiltinAccess(void)
{
    unsigned mask=0;unsigned char header[128];
    for(unsigned index=0;index<10;++index){
        struct u_FAT_FILE *file=native_fs_fopen((const char*)ACCESS_WORD(0x2387b70+index*4u),(const char*)0x2206668);
        if(file){
            native_fs_abs_read(header,0,128,file);
            if(!native_runtime_strcmp((unsigned)header+28,ACCESS_WORD(0x2387be8+index*4u)))
                mask|=((const volatile unsigned*)resource_bits)[index];
            native_fs_fclose(file);
        }
    }
    mask|=0xc00;ACCESS_WORD(0x2387bb8)=mask;
    ACCESS_BYTE(0x2387bbc)=native_fs_access((const char*)0x220666c,0)==-1?1:0;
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
#define CLEAR_RESOURCE_CACHE(name,base) \
 ACCESS_FN(name) void name(void){ \
  native_runtime_memset(base,0,40);native_runtime_memset((base)+40,0,40); \
  native_runtime_memset((base)+80,0,1000);native_runtime_memset((base)+1080,0,1000); \
  native_runtime_memset((base)+2080,0,1000);native_runtime_memset((base)+3080,0,1000);}
/* Verified original cache bases are appended by the readonly CFG installer. */

CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache0,0x23808fcu)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache1,0x2387ef4u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache2,0x2390880u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache3,0x2388eecu)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache4,0x2389ee4u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache5,0x238f888u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache6,0x238aee4u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache7,0x238bedcu)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache8,0x238ced4u)
CLEAR_RESOURCE_CACHE(native_launcher_ClearResourceCache9,0x238deccu)
