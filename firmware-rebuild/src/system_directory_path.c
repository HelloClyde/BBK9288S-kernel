/* SPDX-License-Identifier: Apache-2.0
 * Original utility for building a backslash-separated directory path.
 * A valid target path must fit the firmware's 1024-byte local path field. */
#include "native_runtime.h"
int native_fs_access(const char *,int);
int native_fs_mkdir(const char *);

__attribute__((used,noinline,section(".c_native_system_CreateDirectoryPath")))
int native_system_CreateDirectoryPath(const char *path)
{
    char prefix[1024];
    if(!path || !*path)return -1;
    if(!native_fs_access(path,0))return 0;
    unsigned separator=native_runtime_strchr((unsigned)path,'\\');
    if(!separator || !*(const char *)(separator+1u))return -3;
    do {
        separator=native_runtime_strchr(separator+1u,'\\');
        unsigned count=separator?separator-(unsigned)path:native_runtime_strlen((unsigned)path);
        native_runtime_memcpy((unsigned)prefix,(unsigned)path,count);
        prefix[count]=0;
        int status=native_fs_access(prefix,0);
        if(status==-2)return -2;
        if(status==-1 && native_fs_mkdir(prefix)==-1)return -2;
    }while(separator);
    return 0;
}
