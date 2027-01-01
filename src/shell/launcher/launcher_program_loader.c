/* SPDX-License-Identifier: Apache-2.0
 * Factory executable validation/load policy, recovered from actual CFG.
 * In particular, the original "type check" is strcpy(header+12,"exe"):
 * it rewrites the field and does not reject a different file type.
 */
#include "native_program_memory.h"
#include "native_launcher_file_header.h"
#include "native_launcher_resources.h"
#include "native_launcher_flow.h"
__attribute__((used,aligned(4),section(".bss.native_launcher_file_header")))
volatile struct BbkLauncherFileHeader native_launcher_file_header;
__attribute__((used,aligned(4),section(".bss.native_launcher_file_entry")))
native_app_entry volatile native_launcher_file_entry;

FLOW_FN(native_launcher_os_version)
unsigned native_launcher_os_version(void){return 0x104;}
/* The scan and load paths share the SDK ExeFileHead fields. The live image
 * descriptor is filled by a separate read and has the same wire offsets. */
enum {
    PROGRAM_MAGIC=0x12345678,
    PROGRAM_EXECUTABLE=1,
    PROGRAM_ERROR_START=offsetof(launcher_exe_header,first.error),
    PROGRAM_ERROR_SIZE=sizeof(((launcher_exe_header*)0)->first.error)
};
_Static_assert(sizeof(launcher_exe_header)==sizeof(struct BbkLauncherFileHeader) &&
               offsetof(launcher_exe_header,first.type)==12 &&
               sizeof(((launcher_exe_header*)0)->first.type)==4 &&
               PROGRAM_ERROR_START==32 && PROGRAM_ERROR_SIZE==32 &&
               offsetof(launcher_exe_header,second.code_offset)==
               offsetof(struct BbkLauncherFileHeader,resource.payload_offset) &&
               offsetof(launcher_exe_header,second.resource_offset)==
               offsetof(struct BbkLauncherFileHeader,resource.image_table_offset),
               "launcher executable and live resource layout");

static unsigned finite_error_text(const volatile launcher_exe_header *header,
                                  char safe[PROGRAM_ERROR_SIZE+1])
{
    /* The factory accepts a terminator anywhere in the remaining header.
     * Keep the bounded fallback when all remaining bytes are nonzero. */
    const volatile unsigned char *bytes=(const volatile unsigned char*)header;
    for(unsigned i=PROGRAM_ERROR_START;i<sizeof(*header);++i)
        if(!bytes[i])return L_ADDR(header->first.error);
    native_runtime_memcpy(L_ADDR(safe),L_ADDR(header->first.error),PROGRAM_ERROR_SIZE);
    safe[PROGRAM_ERROR_SIZE]=0;
    return L_ADDR(safe);
}
FLOW_FN(native_launcher_validate_file)
int native_launcher_validate_file(const char *path)
{
    struct u_FAT_FILE *stream=native_fs_fopen(path,(const char*)START_TEXT(read));
    if(!stream)return 0;
    volatile launcher_exe_header *header=(volatile launcher_exe_header*)native_runtime_malloc(sizeof(*header));
    /* Explicit safe OOM candidate: the factory writes/reads address0 here. */
    if(!header){native_fs_fclose(stream);return 0;}
    native_runtime_memset(L_ADDR(header),0,sizeof(*header));
    unsigned long got=native_fs_fread((void*)header,1,sizeof(*header),stream);
    int valid=0;
    if(got==sizeof(*header) && header->first.magic==PROGRAM_MAGIC){
        unsigned rewritten=native_runtime_strcpy(L_ADDR(header->first.type),START_TEXT(exe));
        if(rewritten){
            unsigned version=native_launcher_os_version();
            if(header->first.os_version>version){
                char safe[PROGRAM_ERROR_SIZE+1];
                unsigned message=finite_error_text(header,safe);
                native_gui_MessageBox(0,(const signed char*)message,(const signed char*)LAUNCH_TEXT(warning),0);
            }else if(header->first.attributes[0]&PROGRAM_EXECUTABLE)valid=1;
        }
    }
    native_fs_fclose(stream);
    native_runtime_free(L_ADDR(header));
    return valid;
}
FLOW_FN(native_launcher_run_file)
int native_launcher_run_file(const char *path,int parameter)
{
    if(!native_launcher_validate_file(path))return -1;
    struct u_FAT_FILE *stream=native_fs_fopen(path,(const char*)START_TEXT(font));
    if(!stream){
        struct ffblk find;
        native_runtime_memset(L_ADDR(&find),0,sizeof(find));
        native_fs_findfirst(path,0,&find);native_fs_findclose(&find);
        return -1;
    }
    /* Factory short SECOND header read leaks this opened stream. Keep the
     * defined error order rather than silently adding a close. */
    if(native_fs_fread((void *)&native_launcher_file_header,1,sizeof(native_launcher_file_header),stream)!=sizeof(native_launcher_file_header))return -1;
    native_fs_fseek(stream,(long)native_launcher_file_header.resource.payload_offset,0);
    /* Exact original application RAM, size/count and ignored seek/read result.
     * The test C modules and caller stack live outside this full1MiB span. */
    native_fs_fread((void*)BBK_APP_BASE,1,BBK_APP_CAPACITY,stream);
    native_fs_fclose(stream);
    int result=native_launcher_file_entry(parameter);
    native_runtime_memset(L_ADDR(&native_launcher_file_header),0,sizeof(native_launcher_file_header));
    return result;
}
__attribute__((used,noinline))
void native_launcher_compat_load_program(unsigned path,unsigned parameter)
{(void)native_launcher_run_file((const char*)path,(int)parameter);}
