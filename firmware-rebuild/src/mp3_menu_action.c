/* SPDX-License-Identifier: Apache-2.0
 * Original 33-slot player menu dispatch and built-in file dialogs. */
#include "native_mp3_rom.h"
#include "native_mp3_menus.h"
#include "file_dialog_abi.h"

static int player_dialog(int window,FileDialogInfo *info)
{
    native_launcher_visibility(1,0);
    int result=native_gui_FileDialog(window,info);
    native_launcher_visibility(0,0);
    return result;
}

static int format_entry(char *text,unsigned index,mp3_node node)
{
    native_runtime_sprintf(text,MP3_FMT(MP3_MESSAGE(number)),index);
    unsigned n=native_runtime_strlen((unsigned)text);
    text[n]='.';
    return native_mp3_BaseName((const char *)node->payload_address,text+n+1);
}

static int add_files(int window)
{
    FileDialogInfo info;
    native_runtime_memset((unsigned)&info,0,sizeof info);
    info.bOpenFileDlg=1;
    info.dwFlags=2;
    mp3_config *cfg=MP3_CFG;
    info.defualtDir=cfg->path[0] ? cfg->path : (char *)MP3_MESSAGE(music_folder);
    info.filter=MP3_FMT(MP3_MESSAGE(audio_pattern));
    info.attrib=0xff;
    if(player_dialog(window,&info)!=1)return 0;
    const FileDialogPath *head=native_gui_FDlg_GetFPathHead();
    /* r3 is inherited as zero from all three factory ExecuteButton calls.
     * It remains untouched when no dialog entry can be appended. */
    mp3_node node=0;
    if(!native_gui_FDlg_GetStatPosition(head)){
        int first=1,done;
        char path[1024];
        do{
            done=native_gui_FDlg_GetNextPathName(path);
            if(first){
                if(native_runtime_strcmp((unsigned)MP3_CFG->path,(unsigned)path)){
                    MP3_CONFIG_CHANGED=1;
                    unsigned slash=native_runtime_strrchr((unsigned)path,92);
                    if(slash){
                        unsigned n=slash-(unsigned)path+1u;
                        native_runtime_memcpy((unsigned)MP3_CFG->path,(unsigned)path,n);
                        MP3_CFG->path[n]=0;
                    }
                }
                first=0;
            }
            if(native_mp3_PathStatus(path))continue;
            node=native_mp3_Append(MP3_MEDIA,path);
            if((int)node==-3)break;
            if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9])))){
                unsigned count=native_gui_SendMessage(MP3_UI->list,0xf18b,0,0);
                if(format_entry(path,count+1u,node)==-1)break;
                native_gui_SendMessage(MP3_UI->list,0xf180,0,(unsigned)path);
            }
            MP3_CHANGED=1;
        }while(!done);
    }
    native_gui_FDlg_MemFree((FileDialogPath *)head);
    if((int)node==-3)return -3;
    mp3_context c=MP3_MEDIA;
    if(!c->current)c->current=c->head;
    unsigned list=MP3_UI->list;
    if(list){
        int index=native_gui_SendMessage(list,0xf188,0,0);
        native_gui_SendMessage(MP3_UI->list,0xf186,index==-1 ? 0 : index,0);
    }
    return 0;
}

static void remove_selected(int window)
{
    if(!MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9]))))return;
    int index=native_gui_SendMessage(MP3_UI->list,0xf188,0,0);
    if(index==-1)return;
    mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,index);
    if((int)node<0)return;
    char line[1024];
    native_runtime_strcpy((unsigned)line,node->payload_address);
    mp3_context c=MP3_MEDIA;
    int playing=0;
    if(node==c->current){
        playing=c->stop_pending!=1;
        mp3_node next=node->link8;
        if(next)c->current=next;
        else MP3_MEDIA->current=node->link12;
    }
    node=node->link8;
    if(native_mp3_RemoveAt(MP3_MEDIA,index)<0){
        if(playing)native_gui_SendMessage(window,0x824,0xff,0);
        return;
    }
    native_gui_SendMessage(MP3_UI->list,0xf182,index,0);
    int count=index;
    while(node){
        native_runtime_memset((unsigned)line,0,sizeof line);
        if(format_entry(line,(unsigned)count+1u,node)==-1)break;
        native_gui_SendMessage(MP3_UI->list,0xf1aa,count,(unsigned)line);
        node=node->link8;
        ++count;
    }
    if(count<=0)MP3_MEDIA->current=0;
    else if(index>=0){
        if(index>=count)index=count-1;
        c=MP3_MEDIA;
        if(!c->current){
            mp3_node selected=native_mp3_NodeAt(c->head,index);
            MP3_MEDIA->current=selected;
        }
        native_gui_SendMessage(MP3_UI->list,0xf186,index,0);
    }
    if(playing){
        c=MP3_MEDIA;
        if(c->current){
            native_mp3_Stop(c->audio_handle);
            c=MP3_MEDIA;
            c->stop_pending=1;
            MP3_DURATION(c)=0;
            MP3_TIME(c)=0;
            native_gui_PostMessage(window,0x823,0,0);
        }else native_gui_SendMessage(window,0x824,0xff,0);
    }
    MP3_CHANGED=1;
}

static int choose_playlist(int window,char *path,unsigned command)
{
    char directory[1024];
    FileDialogInfo info;
    native_runtime_memset((unsigned)path,0,1024);
    native_runtime_memset((unsigned)&info,0,sizeof info);
    info.bOpenFileDlg=command!=103;
    info.dwFlags=0;
    char *initial=(char *)MP3_MESSAGE(list_folder);
    if(command==102 || command==103){
        mp3_config *cfg=MP3_CFG;
        if(cfg->list_path[0]){
            unsigned slash=native_runtime_strrchr((unsigned)cfg,92);
            if(slash){
                cfg=MP3_CFG;
                native_runtime_memcpy((unsigned)directory,(unsigned)cfg,slash-(unsigned)cfg+1u);
                directory[slash-(unsigned)MP3_CFG+1u]=0;
                initial=directory;
            }
        }
    }
    info.defualtDir=initial;
    info.filter=MP3_FMT(MP3_MESSAGE(list_pattern));
    info.attrib=0xff;
    if(player_dialog(window,&info)==2)return 0;
    const FileDialogPath *head=native_gui_FDlg_GetFPathHead();
    native_gui_FDlg_GetPathName(path,head);
    native_gui_FDlg_MemFree((FileDialogPath *)head);
    return 1;
}

static int open_playlist(int window,char *path)
{
    if(native_runtime_strcmp((unsigned)MP3_CFG,(unsigned)path)){
        MP3_CONFIG_CHANGED=1;
        native_runtime_strcpy((unsigned)MP3_CFG,(unsigned)path);
    }
    int result=native_mp3_LoadPlaylist(MP3_UI->list,MP3_CFG);
    MP3_CHANGED=0;
    if((unsigned)result+5u<=2u)return result;
    if(MP3_MEDIA->audio_handle)native_gui_PostMessage(window,0x824,0xff,0);
    return 0;
}

static int show_editor(int window,const char *path,unsigned char mode)
{
    native_launcher_visibility(1,0);
    int result=native_mp3_OpenEdit(window,path,mode);
    native_launcher_visibility(0,0);
    return result;
}

static int playlist_action(int window,unsigned command)
{
    _Alignas(4) char path[1024];
    if(command==112){
        if(!MP3_MEDIA->head){
            RM_MESSAGE_BOX(native_gui_GetActiveWindow(),MP3_MESSAGE(list_empty),MP3_MESSAGE(alert),0x100000);
            native_gui_InvalidateRect(window,0,0);
            return 0;
        }
        /* Mode 2 operates directly on the active list. The path is unused. */
        int result=show_editor(window,path,2);
        return (unsigned)result+5u<=2u ? result : 0;
    }
    if(!choose_playlist(window,path,command))return 0;
    if(command==102)return open_playlist(window,path);
    if(command==103){
        mp3_context c=MP3_MEDIA;
        if(!native_mp3_SavePlaylist(c->head,c->current,(mp3_config *)path) &&
           !native_runtime_strcmp((unsigned)MP3_CFG,(unsigned)path))MP3_CHANGED=0;
        return 0;
    }
    MP3_EDIT_AGAIN=0;
    if(command==110){
        int result=show_editor(window,path,0);
        if((unsigned)result+5u<=2u)return result;
        if(MP3_EDIT_AGAIN!=1)return 0;
    }
    int result=show_editor(window,path,1);
    if((unsigned)result+5u<=2u)return result;
    MP3_CHANGED=1;
    return 0;
}

static void stop_current(int handle)
{
    native_mp3_Stop(handle);
    mp3_context c=MP3_MEDIA;
    c->audio_handle=0;
    c->stop_pending=1;
}

static void setup_action(int window,unsigned kind)
{
    native_launcher_visibility(1,0);
    unsigned char selected=RM_B((unsigned)MP3_MEDIA+(kind ? 0x42cu : 0x428u));
    int result=native_mp3_OpenSetup(window,kind,selected);
    if(result!=-1){
        if(kind)MP3_EQ(MP3_MEDIA)=result;
        else{
            if(MP3_MEDIA->playback_mode!=(unsigned)result){
                if(result==4){
                    unsigned list=MP3_UI->list;
                    if(list)native_gui_SendMessage(list,0xf186,0,0);
                    mp3_context c=MP3_MEDIA;
                    int handle=c->audio_handle;
                    if(handle && c->stop_pending!=1)stop_current(handle);
                    c=MP3_MEDIA;
                    c->current=c->head;
                    native_gui_PostMessage(window,0x823,0,0);
                }else{
                    mp3_context c=MP3_MEDIA;
                    unsigned previous=c->playback_mode;
                    if(previous!=(unsigned)result && previous==4){
                        int handle=c->audio_handle;
                        if(handle){
                            stop_current(handle);
                            native_gui_PostMessage(window,0x823,0,0);
                        }
                    }
                }
            }
            MP3_MEDIA->playback_mode=result;
        }
    }
    native_launcher_visibility(0,0);
}

RM_FN(native_mp3_MenuAction)
int native_mp3_MenuAction(int window,int command)
{
    switch(command){
    case 100:return add_files(window);
    case 101:remove_selected(window);return 0;
    case 102:case 103:case 110:case 111:case 112:return playlist_action(window,command);
    case 131:case 132:setup_action(window,command==131);return 0;
    default:return -7;
    }
}
