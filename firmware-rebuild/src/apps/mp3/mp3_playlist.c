/* SPDX-License-Identifier: Apache-2.0
 * Factory text playlist reader and listbox population. */
#include "native_mp3_rom.h"
#include "native_mp3_playlist.h"

RM_FN(native_mp3_ReadLine)
int native_mp3_ReadLine(char *dest,unsigned capacity,struct u_FAT_FILE *file)
{
    if(!file || !capacity || !dest)return -1;
    unsigned pos=(unsigned)native_fs_ftell(file);
    unsigned n=native_fs_fread(dest,1,capacity-1u,file);
    for(unsigned i=0;i<n;++i){
        if(dest[i]==13){
            dest[i]=0;
            native_fs_fseek(file,(long)(pos+i+2u),0);
            return (int)i;
        }
    }
    dest[n]=0;
    native_fs_fseek(file,(long)(pos+n),0);
    return (int)n;
}

RM_FN(native_mp3_ReadPlaylist)
int native_mp3_ReadPlaylist(mp3_context c,const char *path,char *selected)
{
    char magic[9];
    native_runtime_memset((unsigned)magic,0,sizeof magic);
    struct u_FAT_FILE *file=native_fs_fopen(path,(const char *)MP3_MESSAGE(read_mode));
    if(!file)return -1;
    unsigned n=native_runtime_strlen(MP3_MESSAGE(playlist_signature));
    if(!native_fs_fread(magic,n,1,file)){
        native_fs_fclose(file);
        return -1;
    }
    if(native_runtime_strcmp((unsigned)magic,MP3_MESSAGE(playlist_signature))){
        native_fs_fclose(file);
        return -5;
    }
    native_fs_fseek(file,4,1);
    native_fs_fseek(file,11,1);
    /* The stock error return at 0207022A reads a separate scratch word.
     * With a non-null file and 1025-byte buffer ReadLine returns 0..1024. */
    struct {char line[1025]; volatile int scratch;} parser;
    _Static_assert(offsetof(__typeof__(parser),scratch)==0x404,"reader frame");
    native_runtime_memset((unsigned)parser.line,0,1025);
    if(native_mp3_ReadLine(parser.line,1025,file)<0)goto invalid;
    native_fs_fseek(file,2,1);
    if(selected)native_runtime_strcpy((unsigned)selected,(unsigned)parser.line);
    c->head=native_mp3_FreeList(c->head);
    while(!native_fs_feof(file)){
        native_runtime_memset((unsigned)parser.line,0,1024);
        if(native_mp3_ReadLine(parser.line,1025,file)<0)goto invalid;
        if(!native_mp3_PathStatus(parser.line) && (int)native_mp3_Append(c,parser.line)==-3){
            native_fs_fclose(file);
            return -3;
        }
        native_fs_fseek(file,2,1);
    }
    native_fs_fclose(file);
    return 0;
invalid:
    native_fs_fclose(file);
    return parser.scratch;
}

RM_FN(native_mp3_LoadPlaylist)
int native_mp3_LoadPlaylist(unsigned list,mp3_config *cfg)
{
    char text[1024];
    if(!MP3_MEDIA->state){
        if(!cfg || !cfg->list_path[0])return -1;
        int status=native_mp3_ReadPlaylist(MP3_MEDIA,(const char *)cfg,text);
        mp3_context c=MP3_MEDIA;
        c->current=c->head;
        if(status<0)return status;
    }
    if(!list)return 0;
    mp3_node node=MP3_MEDIA->head;
    native_gui_SendMessage(list,0xf184,0,0);
    if(!node)return 0;
    mp3_context c=MP3_MEDIA;
    mp3_node current=c->current;
    int selected=current ? native_mp3_PositionOf(c->head,current) : 0;
    int count=0;
    while(node){
        ++count;
        native_runtime_memset((unsigned)text,0,sizeof text);
        native_runtime_sprintf(text,MP3_FMT(MP3_MESSAGE(number)),count);
        unsigned n=native_runtime_strlen((unsigned)text);
        text[n++]='.';
        if(MP3_MEDIA->state==1 && native_mp3_PathStatus((const char *)node->payload_address)==-1){
            --count;
            node=node->link8;
            native_mp3_RemoveAt(MP3_MEDIA,count);
            continue;
        }
        if(native_mp3_BaseName((const char *)node->payload_address,text+n)==-1){
            --count;
            break;
        }
        native_gui_SendMessage(list,0xf180,0,(unsigned)text);
        node=node->link8;
    }
    if(count>0)native_gui_SendMessage(list,0xf186,selected<0 || selected>=count ? 0 : selected,0);
    return 0;
}

RM_FN(native_mp3_ReloadPlaylist)
int native_mp3_ReloadPlaylist(unsigned list)
{return native_mp3_LoadPlaylist(list,MP3_CFG);}
