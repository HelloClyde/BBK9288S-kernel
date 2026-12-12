/* SPDX-License-Identifier: Apache-2.0
 * Factory executable validation/load policy, recovered from actual CFG.
 * In particular, the original "type check" is strcpy(header+12,"exe"):
 * it rewrites the field and does not reject a different file type.
 */
#include "native_launcher_flow.h"
FLOW_FN(native_launcher_os_version)
unsigned native_launcher_os_version(void){return 0x104;}
static unsigned finite_error_text(unsigned header,char safe[33])
{
    for(unsigned i=32;i<256;++i)if(!L_B(header+i))return header+32;
    native_runtime_memcpy(L_ADDR(safe),header+32,32);safe[32]=0;
    return L_ADDR(safe);
}
FLOW_FN(native_launcher_validate_file)
int native_launcher_validate_file(const char *path)
{
    struct u_FAT_FILE *stream=native_fs_fopen(path,(const char*)0x21e5a34);
    if(!stream)return 0;
    unsigned header=native_runtime_malloc(256);
    /* Explicit safe OOM candidate: the factory writes/reads address0 here. */
    if(!header){native_fs_fclose(stream);return 0;}
    native_runtime_memset(header,0,256);
    unsigned long got=native_fs_fread((void*)header,1,256,stream);
    int valid=0;
    if(got==256 && L_W(header+80)==0x12345678){
        unsigned rewritten=native_runtime_strcpy(header+12,0x21e5a38);
        if(rewritten){
            unsigned version=native_launcher_os_version();
            if(L_W(header+20)>version){
                char safe[33];unsigned message=finite_error_text(header,safe);
                native_launcher_backend_MessageBox(0,message,0x21e5944,0);
            }else if(L_B(header+28)&1u)valid=1;
        }
    }
    native_fs_fclose(stream);native_runtime_free(header);return valid;
}
FLOW_FN(native_launcher_run_file)
int native_launcher_run_file(const char *path,int parameter)
{
    if(!native_launcher_validate_file(path))return -1;
    struct u_FAT_FILE *stream=native_fs_fopen(path,(const char*)0x21e5a30);
    if(!stream){
        struct ffblk find;
        native_runtime_memset(L_ADDR(&find),0,sizeof(find));
        native_fs_findfirst(path,0,&find);native_fs_findclose(&find);
        return -1;
    }
    /* Factory short SECOND header read leaks this opened stream. Keep the
     * defined error order rather than silently adding a close. */
    if(native_fs_fread((void*)0x22e2f00,1,256,stream)!=256)return -1;
    native_fs_fseek(stream,(long)L_W(0x22e2f98),0);
    /* Exact original application RAM, size/count and ignored seek/read result.
     * The test C modules and caller stack live outside this full1MiB span. */
    native_fs_fread((void*)0x2700000,1,0x100000,stream);
    native_fs_fclose(stream);
    int result=((native_app_entry)L_W(0x238084c))(parameter);
    native_runtime_memset(0x22e2f00,0,256);
    return result;
}
__attribute__((used,noinline))
void native_launcher_compat_load_program(unsigned path,unsigned parameter)
{(void)native_launcher_run_file((const char*)path,(int)parameter);}
