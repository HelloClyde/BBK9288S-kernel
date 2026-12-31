/* SPDX-License-Identifier: Apache-2.0
 * Stock touch actions. A press inside a button consumes the event even
 * when the release moves outside that button. All rectangles are inclusive. */
#include "native_mp3_rom.h"
#include "native_mp3_actions.h"
#define MENU_FILE RM_W(BBK_MP3_RUNTIME_MENU_FILE_ADDR)
#define MENU_SOUND RM_W(BBK_MP3_RUNTIME_MENU_SOUND_ADDR)
#define MENU_MODE RM_W(BBK_MP3_RUNTIME_MENU_MODE_ADDR)
#define SKIN_KIND RM_W(BBK_MP3_SKIN_KIND_ADDR)
#define SKIN_INDEX RM_W(BBK_MP3_SKIN_INDEX_ADDR)
#define SKIN_COUNT RM_W(BBK_MP3_SKIN_COUNT_ADDR)

static int hit(unsigned box,const volatile mp3_point *down,const volatile mp3_point *up)
{
    int x=down->x,left=RM_W(box),right=RM_W(box+8);
    if(x<left || x>right)return 0;
    int y=down->y,top=RM_W(box+4),bottom=RM_W(box+12);
    if(y<top || y>bottom)return 0;
    x=up->x;
    if(x<left || x>right)return 1;
    y=up->y;
    return y<top || y>bottom ? 1 : 2;
}
static void refresh_volume(void)
{
    unsigned char pos=native_settings_SecondaryVolumePercent();
    MP3_VOL(MP3_MEDIA)=pos;
    SettingsSlider *s=MP3_UI->volume;
    s->SetPos(s,pos);
}
static int file_menu(int window)
{
    int idx=0;
    if(SKIN_KIND==1){
        unsigned open=!MENU_FILE;
        MENU_FILE=open;
        if(!open)return 0;
        idx=native_mp3_SelectMenu(MP3_PANEL(file_menu),&MP3_SECONDARY,window);
        if(idx<0){
            if(idx==-2)MENU_FILE=0;
            return 0;
        }
    }
    int result=native_mp3_MenuAction(window,idx+100);
    native_gui_SetFocus(MP3_UI->list);
    refresh_volume();
    MENU_FILE=0;
    return result;
}
static int sound_menu(int window)
{
    unsigned open=!MENU_SOUND;
    MENU_SOUND=open;
    if(!open)return 0;
    int index,result=0;
    if(SKIN_KIND==1){
        index=native_mp3_SelectMenu(MP3_PANEL(list_menu),&MP3_SECONDARY,window);
        if(index>=0){
            result=native_mp3_MenuAction(window,index+110);
            refresh_volume();
            native_gui_SetFocus(MP3_UI->list);
        }
    }else{
        unsigned skin=MP3_LAYOUT;
        RM_W(BBK_MP3_WINDOW_SOUND_X_ADDR)=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[21].left));
        RM_W(BBK_MP3_WINDOW_SOUND_Y_ADDR)=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[21].top));
        RM_W(BBK_MP3_WINDOW_SOUND_SELECTED_ADDR)=MP3_EQ(MP3_MEDIA);
        result=index=native_mp3_SelectMenu(BBK_MP3_WINDOW_SOUND_ADDR,&MP3_SECONDARY,window);
        if(index>=0){
            MP3_EQ(MP3_MEDIA)=index;
            native_audio_DriverSetEQ(index);
        }
    }
    if(index>=0 || index==-2)MENU_SOUND=0;
    return result;
}
static void stop_for_mode(int handle)
{
    native_mp3_Stop(handle);
    mp3_context c=MP3_MEDIA;
    c->audio_handle=0;
    c->stop_pending=1;
}
static void set_playback_mode(int window,unsigned index)
{
    /* The compact skin clears mode before testing for preview playback. */
    mp3_context c=MP3_MEDIA;
    c->playback_mode=0;
    if(index==4){
        int handle=c->audio_handle;
        if(handle && c->stop_pending!=1)stop_for_mode(handle);
        c=MP3_MEDIA;
        c->current=c->head;
        native_gui_PostMessage(window,0x823,0,0);
        unsigned list=MP3_UI->list;
        if(list)native_gui_SendMessage(list,0xf186,0,0);
    }else if(index){
        c=MP3_MEDIA;
        unsigned previous=c->playback_mode;
        if(previous!=index && previous==4){
            int handle=c->audio_handle;
            if(handle){
                stop_for_mode(handle);
                native_gui_PostMessage(window,0x823,0,0);
            }
        }
    }
    MP3_MEDIA->playback_mode=index;
}
static int mode_menu(int window)
{
    unsigned open=!MENU_MODE;
    MENU_MODE=open;
    if(!open)return 0;
    int index,result=0;
    if(SKIN_KIND==1){
        index=native_mp3_SelectMenu(MP3_PANEL(play_menu),&MP3_SECONDARY,window);
        if(index>=0){
            result=native_mp3_MenuAction(window,index+131);
            refresh_volume();
            native_gui_SetFocus(MP3_UI->list);
            MENU_MODE=0;
        }
    }else{
        unsigned skin=MP3_LAYOUT;
        RM_W(BBK_MP3_WINDOW_MODE_X_ADDR)=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[22].left));
        RM_W(BBK_MP3_WINDOW_MODE_Y_ADDR)=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[22].top));
        RM_W(BBK_MP3_WINDOW_MODE_SELECTED_ADDR)=MP3_MEDIA->playback_mode;
        index=native_mp3_SelectMenu(BBK_MP3_WINDOW_MODE_ADDR,&MP3_SECONDARY,window);
        if(index>=0){
            MENU_MODE=0;
            set_playback_mode(window,index);
        }
    }
    if(index==-2)MENU_MODE=0;
    return result;
}
static int play_button(int window,unsigned skin)
{
    if(MP3_MEDIA->stop_pending==1){
        if(RM_W(skin+BBK_MP3_SKIN_OFF(options[9]))){
            int i=native_gui_SendMessage(MP3_UI->list,0xf188,0,0);
            if(i!=-1){
                mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,i);
                if((int)node==-1)return -1;
                MP3_MEDIA->current=node;
            }
        }
    }else if(MP3_MEDIA->stop_pending!=2){
        mp3_context c=MP3_MEDIA;
        if(!c->stop_pending && c->playback_mode!=4)native_gui_SendMessage(window,0x825,0,0);
        return 0;
    }
    native_gui_SendMessage(window,0x823,0,0);
    return 0;
}
static void seek_button(int forward)
{
    mp3_context c=MP3_MEDIA;
    int handle=c->audio_handle;
    if(handle<=0)return;
    if(c->playback_mode==4){
        native_audio_Seek(handle,0,forward ? 2 : 0);
        return;
    }
    c=MP3_MEDIA;
    if(forward){
        if((int)(MP3_TIME(c)+10000u)<(int)MP3_DURATION(c))native_audio_Seek(c->audio_handle,10000,1);
        else if((int)MP3_TIME(c)<(int)MP3_DURATION(c))native_audio_Seek(c->audio_handle,0,2);
    }else if((int)MP3_TIME(c)<=9999)native_audio_Seek(c->audio_handle,0,0);
    else native_audio_Seek(MP3_MEDIA->audio_handle,-10000,1);
}
static void text_button(int window)
{
    mp3_context c=MP3_MEDIA;
    if(c->audio_handle && !c->has_text){
        const native_audio_lyric_tag *tag=native_audio_GetLyric(0);
        if(tag && !MP3_MEDIA->blm_file){
            unsigned count=tag->Length>1023 ? 1024u : (unsigned)tag->Length;
            c=MP3_MEDIA;
            c->text_length=count;
            native_runtime_memcpy((unsigned)c+20,(unsigned)tag->CurText,count);
            RM_B((unsigned)MP3_MEDIA+20+count)=0;
            MP3_MEDIA->has_text=1;
        }else{
            MP3_MEDIA->lyric_text[0]=0;
            c=MP3_MEDIA;
            c->has_text=0;
            c->text_length=0;
        }
    }
    if(MP3_MEDIA->has_text){
        if(MP3_MEDIA->playback_mode!=4){
            if(!MP3_UI->popover){
                unsigned overlay=native_mp3_OpenOverlay(window);
                MP3_UI->popover=overlay;
            }else native_gui_PostMessage(MP3_UI->popover,0x66,0,0);
            return;
        }
        if(MP3_MEDIA->has_text){
            c=MP3_MEDIA;
            if(c->audio_handle && c->playback_mode==4)
                RM_MESSAGE_BOX(native_gui_GetActiveWindow(),MP3_MESSAGE(preview_lyrics),MP3_MESSAGE(alert),0x100000);
            return;
        }
    }
    if(MP3_MEDIA->audio_handle)
        RM_MESSAGE_BOX(native_gui_GetActiveWindow(),MP3_MESSAGE(missing_lyrics),MP3_MESSAGE(alert),0x100000);
}
static void remove_controls(unsigned skin)
{
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[9]))){
        native_gui_DestroyControl(MP3_UI->list);
        MP3_UI->list=0;
    }
    if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[10])))){
        unsigned overlay=MP3_UI->popover;
        if(overlay){
            native_gui_SendMessage(overlay,0x66,0,0);
            MP3_UI->popover=0;
        }
    }
    SettingsSlider *s=MP3_UI->seek;
    if(s){
        s->Destroy(s);
        mp3_controls_ref ui=MP3_UI;
        ui->seek=0;
        ui->seek_hwnd=0;
    }
    s=MP3_UI->volume;
    if(s){
        s->Destroy(s);
        mp3_controls_ref ui=MP3_UI;
        ui->volume=0;
        ui->volume_hwnd=0;
    }
}
static int refill_list(void)
{
    int result=0;
    unsigned index=0;
    for(mp3_node p=MP3_MEDIA->head;p;p=p->link8){
        char line[1024];
        native_runtime_memset((unsigned)line,0,sizeof line);
        native_runtime_sprintf(line,MP3_FMT(MP3_MESSAGE(number)),++index);
        unsigned n=native_runtime_strlen((unsigned)line);
        line[n]='.';
        result=native_mp3_BaseName((const char *)p->payload_address,line+n+1);
        if(result==-1)break;
        native_gui_SendMessage(MP3_UI->list,0xf180,0,(unsigned)line);
    }
    mp3_context c=MP3_MEDIA;
    int selected=native_mp3_PositionOf(c->head,c->current);
    if(selected>=0)native_gui_SendMessage(MP3_UI->list,0xf186,selected,0);
    return result;
}
static int switch_skin(int window,unsigned skin)
{
    remove_controls(skin);
    unsigned last=SKIN_COUNT-1u,index=SKIN_INDEX;
    SKIN_INDEX=(int)index>=(int)last ? 0 : index+1u;
    skin=RM_W(BBK_MP3_RUNTIME_CURRENT_ADDR+4u*SKIN_INDEX);
    MP3_LAYOUT=skin;
    SKIN_KIND=RM_W(skin);
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[9]))){
        /* Re-creation uses the fixed factory list bounds. */
        unsigned x=RM_W(MP3_PANEL(controls[0].left)),y=RM_W(MP3_PANEL(controls[0].top));
        unsigned w=RM_W(MP3_PANEL(controls[0].right))-x+1u,h=RM_W(MP3_PANEL(controls[0].bottom))-y+1u;
        unsigned list=native_gui_CreateWindowEx(MP3_MESSAGE(list_class),0,0x48488001u,0,201,x,y,w,h,window,0);
        MP3_UI->list=list;
        if(list==~0u)return -1;
        native_gui_SendMessage(MP3_UI->list,0x131,0,(unsigned)MP3_FONT);
        native_gui_SendMessage(MP3_UI->list,0xf1a0,0,12);
    }
    SettingsSlider *s=native_settings_CreateSlider(0,(const SettingsRectangle *)(MP3_LAYOUT+((int)BBK_MP3_SKIN_OFF(rectangles[6].left))),
                                                   0,0,0,0,window,205);
    MP3_UI->seek=s;
    if(s->m_hwnd==-1)return -1;
    mp3_controls_ref ui=MP3_UI;
    ui->seek_hwnd=ui->seek->m_hwnd;
    mp3_context c=MP3_MEDIA;
    if(c->audio_handle && c->stop_pending!=1){
        native_audio_status status;
        native_runtime_memset((unsigned)&status,0,sizeof status);
        native_audio_GetStatus(MP3_MEDIA->audio_handle,&status);
        c=MP3_MEDIA;
        MP3_TIME(c)=status.CurrentTime;
        if(c->playback_mode==4 && status.TotalTime>10000)MP3_DURATION(c)=10000;
        else MP3_DURATION(MP3_MEDIA)=status.TotalTime;
        s=MP3_UI->seek;
        int high=native_runtime_map_divide(MP3_DURATION(MP3_MEDIA),1000);
        s->SetRange(s,0,high,1);
        s=MP3_UI->seek;
        int pos=native_runtime_map_divide(MP3_TIME(MP3_MEDIA),1000);
        s->SetPos(s,pos);
    }
    if(MP3_MEDIA->stop_pending==1){
        s=MP3_UI->seek;
        s->Disable(s);
    }
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[5]))){
        s=native_settings_CreateSlider(0,(const SettingsRectangle *)(skin+((int)BBK_MP3_SKIN_OFF(rectangles[5].left))),0,0,0,0,window,206);
        MP3_UI->volume=s;
        if(s->m_hwnd==-1)return -1;
        ui=MP3_UI;
        s=ui->volume;
        ui->volume_hwnd=s->m_hwnd;
        s->SetRange(s,0,100,1);
        s=MP3_UI->volume;
        s->SetPos(s,MP3_VOL(MP3_MEDIA));
    }
    int result=MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9]))) ? refill_list() : 0;
    native_gui_UpdateWindow(MP3_UI->window,1);
    return result;
}
static void player_help(int window)
{
    unsigned text=MP3_PANEL(help_standard);
    if(SKIN_KIND){
        unsigned overlay=MP3_UI->popover;
        if(overlay)native_gui_PostMessage(overlay,0x66,0,0);
        text=MP3_PANEL(help_skin);
    }
    native_launcher_visibility(1,0);
    native_gui_Help(window,(unsigned char *)text);
    native_launcher_visibility(0,0);
    native_gui_SetFocus(MP3_UI->list);
    refresh_volume();
}

RM_FN(native_mp3_ExecuteButton)
int native_mp3_ExecuteButton(int window,const volatile mp3_point *down,const volatile mp3_point *up)
{
    unsigned skin=MP3_LAYOUT;
    int h;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[11])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[20].left),down,up))){
        int result=h==2 ? file_menu(window) : 0;
        MENU_SOUND=0;
        MENU_MODE=0;
        return result;
    }
    MENU_FILE=0;
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[11])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[21].left),down,up))){
        int result=h==2 ? sound_menu(window) : 0;
        MENU_FILE=0;
        MENU_MODE=0;
        return result;
    }
    MENU_SOUND=0;
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[11])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[22].left),down,up))){
        int result=h==2 ? mode_menu(window) : 0;
        MENU_SOUND=0;
        MENU_FILE=0;
        return result;
    }
    MENU_MODE=0;
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[1])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[1].left),down,up))){
        if(h==2)native_gui_PostMessage(window,0x66,0,0xfd);
        return 0;
    }
    if((h=hit(MP3_LAYOUT+BBK_MP3_SKIN_OFF(rectangles[8].left),down,up))){
        if(h==2 && MP3_MEDIA->playback_mode!=4){
            MP3_DIRECTION=2;
            native_gui_PostMessage(window,0x826,0,0);
        }
        return 0;
    }
    skin=MP3_LAYOUT;
    if((h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[7].left),down,up)))return h==2 ? play_button(window,skin) : 0;
    skin=MP3_LAYOUT;
    if((h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[11].left),down,up))){
        if(h==2){
            unsigned stop=MP3_MEDIA->stop_pending;
            if(!stop || stop==2)native_gui_PostMessage(window,0x824,0,0);
        }
        return 0;
    }
    if((h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[12].left),down,up))){
        if(h==2 && MP3_MEDIA->playback_mode!=4){
            MP3_DIRECTION=1;
            native_gui_PostMessage(window,0x826,0,0);
        }
        return 0;
    }
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[6])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[9].left),down,up))){
        if(h==2)seek_button(0);
        return 0;
    }
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[7])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[10].left),down,up))){
        if(h==2)seek_button(1);
        return 0;
    }
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[8])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[13].left),down,up))){
        if(h==2)text_button(window);
        return 0;
    }
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[12])) && (h=hit(skin+BBK_MP3_SKIN_OFF(rectangles[19].left),down,up)))return h==2 ? switch_skin(window,skin) : 0;
    h=hit(MP3_LAYOUT+BBK_MP3_SKIN_OFF(rectangles[18].left),down,up);
    if(!h)return -7;
    if(h==2)player_help(window);
    return 0;
}
