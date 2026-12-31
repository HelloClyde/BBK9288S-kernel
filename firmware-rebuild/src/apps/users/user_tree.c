/* SPDX-License-Identifier: Apache-2.0
 * Factory account directory traversal, 0x0206573e..0x02065ac0.
 * Keep isolated from real storage pending runtime review. In particular,
 * the initial chdir result and several other errors are ignored by design
 * in this translation to preserve the factory behavior. */
#include "resource_manager_abi.h"

_Static_assert(sizeof(struct ffblk)==0x220 && offsetof(struct ffblk,ff_attrib)==8 &&
               offsetof(struct ffblk,ff_name)==18,"account search record");

static inline __attribute__((always_inline)) unsigned wildcard_at(unsigned path)
{
    return native_runtime_strlen(path)-3u;
}

RM_FN(native_user_RemoveDataTree)
int native_user_RemoveDataTree(const char *path)
{
    /* Original SP offsets 0, 0x190, 0x320, 0x720, 0x928. Five more
     * spill words give a 0x940-byte local frame before saved registers. */
    unsigned patterns[100];
    struct ffblk *found[100];
    char cwd[1024],child[520];
    volatile unsigned failed;
    _Static_assert(sizeof patterns==0x190 && sizeof found==0x190 &&
                   sizeof patterns+sizeof found+sizeof cwd+sizeof child==0x928,
                   "account traversal locals");
    unsigned char depth=0;
    struct ffblk *item;
    unsigned pattern;
    int status;
    failed=0;
    native_fs_getcwd(cwd,sizeof cwd);
    native_fs_chdir(path);
    native_runtime_memset((unsigned)found,0,sizeof found);
    native_runtime_memset((unsigned)patterns,0,sizeof patterns);

enter:
    if(found[depth])native_runtime_free((unsigned)found[depth]);
    if(patterns[depth])native_runtime_free(patterns[depth]);
    found[depth]=(struct ffblk *)native_runtime_malloc(sizeof(struct ffblk));
    if(!found[depth])goto exhausted;
    patterns[depth]=native_runtime_malloc(520);
    if(!patterns[depth])goto exhausted;
    pattern=patterns[depth];
    item=found[depth];
    native_fs_getcwd((char *)pattern,520);
    native_runtime_strcat(pattern,0x221d438u);
    status=native_fs_findfirst((const char *)pattern,15,item);
    while(!(unsigned char)status){
        if(item->ff_attrib&4u){
            /* No allocation check at 0x2065892. Stock writes the name
             * into child, leaving the wildcard in the prompt. */
            unsigned prompt=native_runtime_malloc(1024);
            native_runtime_strcpy(prompt,pattern);
            native_runtime_strcpy((unsigned)child+wildcard_at(pattern),
                                  (unsigned)item->ff_name);
            native_runtime_strcat(prompt,0x221d440u);
            int choice=RM_MESSAGE_BOX(native_gui_GetActiveWindow(),prompt,0x221d138u,1);
            native_runtime_free(prompt);
            if(choice==2)break; /* Only the file scan ends here. */
        }
        native_runtime_strcpy((unsigned)child,pattern);
        native_runtime_strcpy((unsigned)child+wildcard_at(pattern),
                              (unsigned)item->ff_name);
        native_fs_remove(child);
        status=native_fs_findnext(item);
    }
    native_fs_findclose(item);
    status=native_fs_findfirst((const char *)pattern,16,item);
    for(;;){
        if(!(unsigned char)status){
            if(depth<=98){
                native_runtime_strcpy((unsigned)child,pattern);
                native_runtime_strcpy((unsigned)child+wildcard_at(pattern),
                                      (unsigned)item->ff_name);
                if(!native_fs_chdir(child)){
                    ++depth;
                    /* 0x20659bc tests depth<=99 again. Its fallthrough
                     * closes found[depth] then jumps to cleanup, but the
                     * guard at 0x2065966 proves this edge unreachable. */
                    goto enter;
                }
            }
        }else{
            native_fs_findclose(item);
            RM_B(pattern+wildcard_at(pattern))=0;
            native_fs_rmdir((const char *)pattern);
            native_runtime_free(pattern);
            patterns[depth]=0;
            if(!depth)break;
            --depth;
            pattern=patterns[depth];
            item=found[depth];
            /* 0x2065a42 uses the parent pattern including the wildcard. */
            native_fs_chdir((const char *)pattern);
        }
        status=native_fs_findnext(item);
    }
    goto cleanup;

exhausted:
    failed=1;
cleanup:
    /* Both factory loops stop after slot 98 even at maximum depth. */
    for(unsigned i=0;i<99;i++)
        if(found[i])native_runtime_free((unsigned)found[i]);
    for(unsigned i=0;i<99;i++)
        if(patterns[i])native_runtime_free(patterns[i]);
    native_fs_chdir(cwd);
    return failed ? -7 : 0;
}
