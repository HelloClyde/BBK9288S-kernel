/* SPDX-License-Identifier: Apache-2.0
 * Built-in player context shared with the power and media callback paths. */
#include "native_mp3_rom.h"
#include "native_mp3.h"
RM_FN(native_mp3_ResetWindow)
void native_mp3_ResetWindow(void)
{
    RM_B(BBK_MP3_RUNTIME_DIRECTION_ADDR)=0;
    RM_B(BBK_MP3_RUNTIME_CHANGED_ADDR)=0;
    RM_B(BBK_MP3_CONFIG_CHANGED_BASE)=0;
    RM_B(BBK_MP3_RUNTIME_STATE_ADDR)=0;
    native_runtime_memset(BBK_MP3_EDIT_PATH_BASE,0,1024);
    RM_B(BBK_MP3_RUNTIME_EDIT_AGAIN_ADDR)=0;
    MP3_CFG=0;
    RM_H(BBK_MP3_RUNTIME_MARQUEE_OFFSET_ADDR)=0;
    MP3_FONT=0;
    RM_W(BBK_MP3_RUNTIME_EDIT_HEAD_ADDR)=0;
    MP3_SECONDARY=0;
    RM_B(BBK_MP3_RESET_AFTER_FONT_BASE)=0;
    native_runtime_memset(BBK_MP3_SKIN_COUNT_ADDR,0,16);
    RM_W(BBK_MP3_SKIN_INDEX_ADDR)=0;
    RM_W(BBK_MP3_SKIN_COUNT_ADDR)=1;
    MP3_UI=native_mp3_Controls();
    MP3_MEDIA=native_mp3_MediaContext();
    native_runtime_memset((unsigned)MP3_UI,0,sizeof(mp3_controls));
}

RM_FN(native_mp3_ReadSettings)
int native_mp3_ReadSettings(const char *path,mp3_config *cfg)
{
    if(!cfg)return -1;
    struct u_FAT_FILE *f=native_fs_fopen(path,(const char *)MP3_MESSAGE(read_mode));
    if(!f)return -1;
    char header[20];
    int ok=native_fs_fread(header,sizeof header,1,f) &&
           !native_runtime_strcmp((unsigned)header,MP3_PANEL(settings_signature)) &&
           native_fs_fread(cfg,sizeof *cfg,1,f);
    native_fs_fclose(f);
    return ok ? 0 : -1;
}

RM_FN(native_mp3_FreeList)
mp3_node native_mp3_FreeList(mp3_node head)
{
    while(head){
        mp3_node node=head;
        head=node->link8;
        native_runtime_free(node->payload_address);
        native_runtime_free((unsigned)node);
    }
    return 0;
}

RM_FN(native_mp3_NodeAt)
mp3_node native_mp3_NodeAt(mp3_node head,unsigned index)
{
    if(!head)return (mp3_node)~0u;
    unsigned i=0;
    do{
        if(!head->link8)return i<index ? (mp3_node)~0u : head;
        head=head->link8;
        ++i;
    }while(i<=index);
    return head->link12;
}

RM_FN(native_mp3_PositionOf)
int native_mp3_PositionOf(mp3_node head,mp3_node target)
{
    unsigned index=0;
    while(head){
        if(head==target)return (int)index;
        ++index;
        head=head->link8;
    }
    return -1;
}

RM_FN(native_mp3_CountNodes)
int native_mp3_CountNodes(mp3_node head)
{
    if(!head)return -1;
    unsigned count=0;
    do{
        head=head->link8;
        ++count;
    }while(head);
    return (int)count;
}

RM_FN(native_mp3_Stop)
int native_mp3_Stop(int handle)
{
    unsigned state=MP3_MEDIA->stop_pending;
    if(state && state!=2)return -1;
    native_audio_Stop(handle);
    native_audio_Close(handle);
    if(MP3_MEDIA->has_text){
        unsigned overlay=MP3_UI->popover;
        if(overlay)native_gui_PostMessage(overlay,0x66,0,0);
    }
    MP3_MEDIA->has_text=0;
    return 0;
}

RM_FN(native_mp3_Key)
void native_mp3_Key(int window,unsigned unused,unsigned key)
{
    (void)unused;
    if(key==1){
        native_gui_PostMessage(window,0x66,0,0xfd);
        return;
    }
    if(key!=0x1c)return;
    unsigned list=MP3_UI->list;
    if(list){
        int index=native_gui_SendMessage(list,0xf188,0,0);
        if(index<0)return;
        mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,index);
        if((int)node<=0)return;
        mp3_context c=MP3_MEDIA;
        if(node!=c->current){
            int handle=c->audio_handle;
            if(handle){
                native_mp3_Stop(handle);
                c=MP3_MEDIA;
                c->audio_handle=0;
                c->stop_pending=1;
            }
            c=MP3_MEDIA;
            c->current=node;
            if(c->playback_mode==4)c->playback_mode=0;
            native_gui_PostMessage(window,0x823,0,0);
            return;
        }
    }
    if(MP3_MEDIA->stop_pending-1u<=1u){
        native_gui_PostMessage(window,0x823,0,0);
        if(MP3_MEDIA->stop_pending!=2)return;
    }else{
        if(MP3_MEDIA->stop_pending)return;
        native_gui_PostMessage(window,0x825,0,0);
    }
    native_gui_InvalidateRect(window,(const volatile struct native_gui_rectangle *)(MP3_LAYOUT+BBK_MP3_SKIN_OFF(rectangles[7].left)),1);
}
