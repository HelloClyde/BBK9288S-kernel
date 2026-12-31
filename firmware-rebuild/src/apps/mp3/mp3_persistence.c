/* SPDX-License-Identifier: Apache-2.0
 * Original list and player settings files. Preserve the CRLF separators,
 * signed return values, short-write behavior and independent quota checks. */
#include "native_mp3_rom.h"
#include "native_mp3_playlist.h"
#define LIST_MAGIC MP3_MESSAGE(playlist_signature)
#define SETTINGS_MAGIC MP3_PANEL(settings_signature)
#define READ_MODE ((const char *)MP3_MESSAGE(read_mode))
#define WRITE_MODE ((const char *)MP3_MESSAGE(write_mode))

RM_FN(native_mp3_CheckSpace)
int native_mp3_CheckSpace(unsigned kib)
{
    struct diskfree_t free;
    if(native_fs_get_free(0,&free)==-1)return -1;
    if((kib<<10)<=free.avail_clusters*free.sectors_per_cluster*free.bytes_per_sector)return 0;
    RM_MESSAGE_BOX(native_gui_GetActiveWindow(),MP3_MESSAGE(out_of_memory),MP3_MESSAGE(alert),0x100000u);
    return -1;
}

RM_FN(native_mp3_EnsureDirectory)
int native_mp3_EnsureDirectory(const char *path)
{
    char prefix[1024];
    if(!path || !*path)return -1;
    if(!native_fs_access(path,0))return 0;
    unsigned sep=native_runtime_strchr((unsigned)path,92);
    if(!sep)return -1;
    do{
        sep=native_runtime_strchr(sep+1,92);
        unsigned n=sep ? sep-(unsigned)path : native_runtime_strlen((unsigned)path);
        native_runtime_memcpy((unsigned)prefix,(unsigned)path,n);
        prefix[n]=0;
        int status=native_fs_access(prefix,0);
        if(status==-2 || (status==-1 && native_fs_mkdir(prefix)==-1))return -2;
    }while(sep);
    return 0;
}

static struct u_FAT_FILE *open_output(const char *path)
{
    struct u_FAT_FILE *file=native_fs_fopen(path,WRITE_MODE);
    if(!file && !native_mp3_EnsureDirectory((const char *)MP3_MESSAGE(settings_folder)))
        file=native_fs_fopen(path,WRITE_MODE);
    return file;
}

RM_FN(native_mp3_WriteSettings)
int native_mp3_WriteSettings(const char *path,mp3_config *cfg)
{
    if(!cfg)return -2;
    int valid=0;
    struct u_FAT_FILE *file=native_fs_fopen(path,READ_MODE);
    if(file){
        char magic[21];
        native_runtime_memset((unsigned)magic,0,sizeof magic);
        valid=native_fs_fread(magic,20,1,file)==1 &&
              !native_runtime_strcmp((unsigned)magic,SETTINGS_MAGIC);
        native_fs_fclose(file);
    }
    if(!valid && native_mp3_CheckSpace(32)==-1)return -1;
    file=open_output(path);
    if(!file)return -1;
    int ok=native_fs_fwrite((const void *)SETTINGS_MAGIC,20,1,file) &&
           native_fs_fwrite(cfg,sizeof *cfg,1,file);
    native_fs_fclose(file);
    return ok ? 0 : -1;
}

RM_FN(native_mp3_SavePlaylist)
int native_mp3_SavePlaylist(mp3_node head,mp3_node current,mp3_config *cfg)
{
    unsigned separator=0x0a0d0a0du;
    int valid=0;
    const char *path=(const char *)cfg;
    struct u_FAT_FILE *file=native_fs_fopen(path,READ_MODE);
    if(file){
        char magic[20];
        native_runtime_memset((unsigned)magic,0,sizeof magic);
        unsigned n=native_runtime_strlen(LIST_MAGIC);
        valid=(unsigned short)native_fs_fread(magic,n,1,file)==1 &&
              !native_runtime_strcmp((unsigned)magic,LIST_MAGIC);
        native_fs_fclose(file);
    }
    if(!valid && native_mp3_CheckSpace(32)==-1)return -1;
    file=open_output(path);
    if(!file)return -4;
    if(!(unsigned short)native_fs_fwrite((const void *)LIST_MAGIC,native_runtime_strlen(LIST_MAGIC),1,file) ||
       !(unsigned short)native_fs_fwrite(&separator,1,4,file) ||
       !(unsigned short)native_fs_fwrite((const void *)MP3_MESSAGE(bookmark_signature),native_runtime_strlen(MP3_MESSAGE(bookmark_signature)),1,file) ||
       !(unsigned short)native_fs_fwrite(&separator,1,2,file))goto failed;
    if(current){
        unsigned n=(unsigned short)native_runtime_strlen(current->payload_address);
        if(n>1024)n=1024;
        if(n && !(unsigned short)native_fs_fwrite((const void *)current->payload_address,1,n,file))goto failed;
    }
    if(!(unsigned short)native_fs_fwrite(&separator,1,4,file))goto failed;
    for(mp3_node node=head;node;node=node->link8){
        unsigned text=node->payload_address;
        if(!(unsigned short)native_fs_fwrite((const void *)text,native_runtime_strlen(text),1,file) ||
           !(unsigned short)native_fs_fwrite(&separator,4,1,file))goto failed;
    }
    native_fs_fclose(file);
    return 0;
failed:
    native_fs_fclose(file);
    return -1;
}
