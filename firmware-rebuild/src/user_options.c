/* SPDX-License-Identifier: Apache-2.0
 * Stock account data path and modal selection window. */
#include "native_user_dialogs.h"

int native_user_EnsureDirectory(const char *);
int native_user_RecoveryProc(int,int,unsigned,unsigned);

RM_FN(native_user_CheckSpace)
int native_user_CheckSpace(unsigned kib)
{
    struct diskfree_t space;
    if (native_fs_get_free(0,&space)==-1) return -1;
    unsigned free_bytes=space.avail_clusters*space.sectors_per_cluster*space.bytes_per_sector;
    if ((kib<<10)<=free_bytes) return 0;
    USER_NOTICE(native_gui_GetActiveWindow(),0x221d128u);
    return -1;
}

/* Byte conversion used for compatibility with existing account records.
 * The edit controls supply at most 12 bytes, without the trailing NUL. */
RM_FN(native_user_EncodeInput)
void native_user_EncodeInput(unsigned char *input,unsigned char n)
{
    for (unsigned i=0;i<n;i++) {
        unsigned c=input[i];
        if (c-'1'<=8u) c=c=='1' ? '9' : c-1;
        else if (c=='0') c=10;
        else if (c-'A'<26u) c=c+8>'Z' ? c+8-26 : c+8;
        else if (c-'a'<26u) c=c+8>'z' ? c+8-26 : c+8;
        input[i]=(unsigned char)c;
    }
}

RM_FN(native_user_PrepareDataPath)
int native_user_PrepareDataPath(char *dest,unsigned capacity,const void *record,unsigned char named)
{
    if (!dest) return -1;
    char path[1024];
    if (named) {
        native_runtime_strcpy((unsigned)path,0x221d3d4u);
        native_runtime_strcat((unsigned)path,(unsigned)record+8u);
        native_runtime_strcat((unsigned)path,0x221d3e4u);
    } else native_runtime_strcpy((unsigned)path,0x221d400u);
    if (capacity<native_runtime_strlen((unsigned)path)+1u) return -1;
    if (native_fs_access(path,0) && native_user_CheckSpace(128)) return -1;
    if (native_user_EnsureDirectory(path)) {
        USER_NOTICE(native_gui_GetActiveWindow(),0x221d418u);
        return -1;
    }
    native_runtime_strcpy((unsigned)dest,(unsigned)path);
    return 0;
}

RM_FN(native_user_OpenRecovery)
int native_user_OpenRecovery(void)
{
    volatile int result=-1;
    native_gui_main_create create={
        .style=0x28000000u, .caption=0x221d4e8u, .callback=native_user_RecoveryProc,
        .right=159, .bottom=219, .background=native_gui_GetSysPixelIndex(8),
        .additional_data=(unsigned)&result
    };
    unsigned window=native_gui_CreateMainWindow(&create);
    if (window==~0u) return -1;
    native_message message;
    while (native_gui_GetMessage(&message,window)) {
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    return result;
}

RM_FN(native_user_CurrentDataPath)
int native_user_CurrentDataPath(char *dest,unsigned capacity)
{
    return native_user_PrepareDataPath(dest,capacity,(const void *)(USER_LOGIN+4),RM_B(USER_LOGIN));
}
