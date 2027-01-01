/* SPDX-License-Identifier: Apache-2.0
 * Factory MP3 main window. All slider method dispatches use SDK slots.
 * The foreground window and background player share the same media state. */
#include "native_mp3_rom.h"
#include "native_mp3.h"

static void player_status(int window,unsigned char mode)
{
    mp3_context c=MP3_MEDIA;
    int current=MP3_TIME(c);
    int duration=MP3_DURATION(c);
    native_mp3_PaintStatus(window,current,duration,mode);
}

static void player_set_range(const native_audio_status *status)
{
    mp3_context c=MP3_MEDIA;
    MP3_TIME(c)=status->CurrentTime;
    if(c->playback_mode==4 && status->TotalTime>10000)MP3_DURATION(c)=10000;
    else MP3_DURATION(MP3_MEDIA)=status->TotalTime<=999 ? 1000 : status->TotalTime;
    SettingsSlider *s=MP3_UI->seek;
    int end=(int)native_runtime_map_divide(MP3_DURATION(MP3_MEDIA),1000);
    s->SetRange(s,0,end,1);
    s=MP3_UI->seek;
    int position=(int)native_runtime_map_divide(MP3_TIME(MP3_MEDIA),1000);
    s->SetPos(s,position);
}

static int player_make_controls(int window)
{
    unsigned skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[9]))){
        unsigned x=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].left)),y=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].top));
        unsigned w=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].right))-RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].left))+1u;
        unsigned h=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].bottom))-RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[14].top))+1u;
        unsigned list=native_gui_CreateWindowEx(MP3_MESSAGE(list_class),0,0x48488001u,0,201,x,y,w,h,window,0);
        MP3_UI->list=list;
        if(list==~0u)return 0;
        TextLogFont *font=native_gui_CreateLogFont(0,(const signed char *)MP3_MESSAGE(song_font),
              (const signed char *)MP3_MESSAGE(gbk),'r','r','n','c','n','n',12,0);
        MP3_FONT=font;
        native_gui_SendMessage(MP3_UI->list,0x131,0,(unsigned)font);
        native_gui_SendMessage(MP3_UI->list,0xf1a0,0,12);
    }
    SettingsSlider *s=native_settings_CreateSlider(0,(const SettingsRectangle *)(MP3_LAYOUT+((int)BBK_MP3_SKIN_OFF(rectangles[6].left))),
                                                   0,0,0,0,window,205);
    MP3_UI->seek=s;
    if(s->m_hwnd==-1)return 0;
    mp3_controls_ref ui=MP3_UI;
    ui->seek_hwnd=ui->seek->m_hwnd;
    skin=MP3_LAYOUT;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[5]))){
        s=native_settings_CreateSlider(0,(const SettingsRectangle *)(skin+((int)BBK_MP3_SKIN_OFF(rectangles[5].left))),0,0,0,0,window,206);
        MP3_UI->volume=s;
        if(s->m_hwnd==-1)return 0;
        ui=MP3_UI;
        s=ui->volume;
        ui->volume_hwnd=s->m_hwnd;
        s->SetRange(s,0,100,1);
        s=MP3_UI->volume;
        s->SetPos(s,MP3_VOL(MP3_MEDIA));
    }
    return 1;
}

static void player_create(int window)
{
    native_mp3_ResetWindow();
    RM_B(BBK_MP3_RESET_BEFORE_POINT_BASE)=0;
    RM_B(BBK_MP3_RESET_AFTER_POINT_BASE)=0;
    MP3_DOWN->y=0;
    MP3_DOWN->x=0;
    MP3_PRESSED=0;
    MP3_DRAG=0;
    MP3_KEYDOWN=0;
    MP3_UI->window=window;
    MP3_PREVIOUS=~0u;
    MP3_SELECTED=~0u;
    MP3_TAPPED=0;
    mp3_context c=MP3_MEDIA;
    if(!c->state)native_runtime_memset((unsigned)c,0,sizeof *c);
    mp3_config *cfg=(mp3_config *)native_runtime_malloc(sizeof *cfg);
    MP3_CFG=cfg;
    if(!cfg)goto fail;
    native_runtime_memset((unsigned)MP3_CFG,0,sizeof *cfg);
    if(native_mp3_ReadSettings(MP3_PATH,MP3_CFG)){
        MP3_CFG->source=1;
        MP3_CFG->eq=0;
        cfg=MP3_CFG;
        cfg->index=0;
        cfg->volume=50;
        MP3_CFG->mode=0;
        native_runtime_memset((unsigned)MP3_CFG,0,1024);
        native_runtime_memset((unsigned)MP3_CFG+1024,0,1024);
        RM_W(BBK_MP3_SKIN_KIND_ADDR)=1;
    }
    RM_W(BBK_MP3_SKIN_KIND_ADDR)=1;
    RM_W(BBK_MP3_SKIN_INDEX_ADDR)=0;
    MP3_LAYOUT=RM_W(BBK_MP3_RUNTIME_CURRENT_ADDR);
    c=MP3_MEDIA;
    cfg=MP3_CFG;
    MP3_EQ(c)=cfg->eq;
    c->playback_mode=cfg->mode;
    unsigned volume=native_settings_SecondaryVolumePercent();
    c=MP3_MEDIA;
    MP3_VOL(c)=volume;
    native_settings_SetSecondaryVolume(RM_B((unsigned)c+0x430u),0);
    native_audio_DriverSetEQ(MP3_EQ(MP3_MEDIA));
    if(!player_make_controls(window))goto fail;
    unsigned list=MP3_UI->list;
    if((unsigned)native_mp3_LoadPlaylist(list,MP3_CFG)+4u<=2u)goto fail;
    c=MP3_MEDIA;
    if(c->state==1 && c->audio_handle){
        native_audio_status status;
        native_runtime_memset((unsigned)&status,0,sizeof status);
        native_audio_GetStatus(MP3_MEDIA->audio_handle,&status);
        player_set_range(&status);
        native_audio_SetCallBack(MP3_MEDIA->audio_handle,1,(void *)native_gui_power_MediaLyricChanged);
    }else{
        c->stop_pending=1;
        MP3_TIME(c)=0;
        MP3_DURATION(c)=0;
        SettingsSlider *s=MP3_UI->seek;
        s->Disable(s);
    }
    list=MP3_UI->list;
    if(list)native_gui_SetFocus(list);
    MP3_MEDIA->state=0;
    RM_B(BBK_MP3_RUNTIME_DIRECTION_ADDR)=0;
    native_gui_SetTimer(window,0,80);
    return;
fail:
    native_gui_SendMessage(window,0x66,0xff,0);
}

static void player_paint(int window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_DrawSkinImage((int)dc,0,0,0,0,RM_H(MP3_LAYOUT+BBK_MP3_SKIN_OFF(image_ids[0])));
    unsigned list=MP3_UI->list;
    if(list)native_gui_UpdateWindow(list,1);
    native_gui_UpdateWindow(MP3_UI->seek->m_hwnd,1);
    native_gui_UpdateWindow(MP3_UI->volume->m_hwnd,1);
    unsigned secondary=MP3_SECONDARY;
    if(secondary)native_gui_UpdateWindow(secondary,1);
    player_status(window,0);
    unsigned popover=MP3_UI->popover;
    if(popover)native_gui_UpdateWindow(popover,1);
    native_gui_EndPaint(window,dc);
}

static void player_key_up(int window,unsigned wp)
{
    if(MP3_KEYDOWN!=1)return;
    native_mp3_Key(window,0,wp);
    MP3_KEYDOWN=0;
    SettingsSlider *s=MP3_UI->volume;
    unsigned focus=native_gui_GetFocus();
    if((unsigned)s->m_hwnd!=focus){
        s=MP3_UI->seek;
        focus=native_gui_GetFocus();
        if((unsigned)s->m_hwnd!=focus)return;
    }
    if((wp==0x67 || wp==0x6c) && MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9])))){
        native_gui_SetFocus(MP3_UI->list);
        native_gui_PostMessage(MP3_UI->list,0x10,wp,0);
        native_gui_PostMessage(MP3_UI->list,0x12,wp,0);
    }
}

static void player_notify(int window,unsigned wp)
{
    unsigned list=MP3_UI->list;
    if(!list || (unsigned short)wp!=201)return;
    unsigned notify=wp>>16;
    if(notify==1){
        unsigned index=native_gui_SendMessage(list,0xf188,0,0);
        MP3_SELECTED=index;
        if(index==~0u || MP3_PREVIOUS==index)return;
        MP3_TAPPED=0;
        MP3_PREVIOUS=index;
        mp3_context c=MP3_MEDIA;
        if(c->audio_handle)return;
        mp3_node node=native_mp3_NodeAt(c->head,index);
        if((int)node<0)return;
        MP3_MEDIA->current=node;
        native_gui_InvalidateRect(window,0,1);
    }else if(notify==7 && !MP3_KEYDOWN && MP3_PRESSED==1){
        unsigned index;
        if(!MP3_TAPPED){
            index=native_gui_SendMessage(MP3_UI->list,0xf188,0,0);
            MP3_SELECTED=index;
        }else if(MP3_TAPPED==1){
            index=native_gui_SendMessage(MP3_UI->list,0xf188,0,0);
            MP3_SELECTED=index;
            if(index==~0u)return;
            if(MP3_PREVIOUS==index){
                MP3_TAPPED=0;
                native_mp3_Key(window,0,0x1c);
                return;
            }
            index=MP3_SELECTED;
        }else return;
        if(index==~0u)return;
        MP3_TAPPED=1;
        mp3_context c=MP3_MEDIA;
        if(!c->audio_handle && MP3_PREVIOUS!=index){
            mp3_node node=native_mp3_NodeAt(c->head,index);
            if((int)node<0)return;
            MP3_MEDIA->current=node;
            native_gui_InvalidateRect(window,0,1);
        }
        MP3_PREVIOUS=MP3_SELECTED;
    }
}

static void player_release(int window,unsigned lp)
{
    if(MP3_PRESSED!=1){
        MP3_DOWN->y=0;
        MP3_DOWN->x=0;
        return;
    }
    MP3_PRESSED=0;
    mp3_point up={(short)lp,(short)(lp>>16)};
    mp3_point down;
    down.x=MP3_DOWN->x;
    down.y=MP3_DOWN->y;
    int result=native_mp3_ExecuteButton(window,&down,&up);
    if((unsigned)result+4u<=2u || result==-6){
        MP3_DOWN->y=0;
        MP3_DOWN->x=0;
        native_gui_PostMessage(window,0x66,0xff,0);
    }else native_mp3_PaintButton(window,&down,1);
}

static void player_feedback(int window,unsigned value,int seek)
{
    /* Keep the text address calculation ahead of the skin option test.
     * Otherwise C33 may put a stack ADD after CMP and draw feedback
     * even when this skin disables it. Only the pointer is volatile. */
    char storage[52];
    char *volatile buffer=storage;
    if(!MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[2]))))return;
    native_gui_SetInstantPaint(1);
    volatile struct native_gui_device_context *dc=native_gui_GetClientDC(window);
    TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
    char *text=buffer;
    if(seek){
        int hours=(int)native_runtime_map_divide(value,3600);
        unsigned rest=native_runtime_signed_remainder(value,3600);
        int minutes=(int)native_runtime_map_divide(rest,60);
        int seconds=(int)native_runtime_signed_remainder(value,60);
        native_runtime_strcpy((unsigned)text,MP3_MESSAGE(jump));
        unsigned offset=6;
        if(!hours){
            native_runtime_sprintf(text+6,MP3_FMT(MP3_MESSAGE(format_minutes)),minutes,seconds);
            offset=11;
        }else if(hours<=99){
            native_runtime_sprintf(text+6,MP3_FMT(MP3_MESSAGE(format_hours)),hours,minutes,seconds);
            offset=14;
        }else if(hours<=999){
            native_runtime_sprintf(text+6,MP3_FMT(MP3_MESSAGE(format_long_hours)),hours,minutes,seconds);
            offset=15;
        }
        native_runtime_strcat((unsigned)text+offset,MP3_MESSAGE(progress_open));
        offset+=2;
        mp3_context c=MP3_MEDIA;
        unsigned percent;
        if((int)MP3_DURATION(c)>999){
            unsigned duration=native_runtime_map_divide(MP3_DURATION(c),1000);
            percent=native_runtime_map_divide(value*100u,duration);
        }else percent=native_runtime_map_divide(value*100000u,MP3_DURATION(MP3_MEDIA));
        native_runtime_sprintf(text+offset,MP3_FMT(MP3_MESSAGE(number)),(int)percent);
        native_runtime_strcat((unsigned)text,MP3_MESSAGE(progress_close));
    }else{
        native_runtime_strcpy((unsigned)text,MP3_MESSAGE(volume));
        native_runtime_sprintf(text+5,MP3_FMT(MP3_MESSAGE(number)),(int)value);
        native_runtime_strcat((unsigned)text,MP3_MESSAGE(percent));
    }
    int length=(int)native_runtime_strlen((unsigned)text);
    while(length<=21)text[length++]=' ';
    text[length]=0;
    unsigned skin=MP3_LAYOUT;
    int x=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].left)),y=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].top));
    native_gui_TextOutLen((int)dc,x,y,(const signed char *)text,-1);
    if(font)native_gui_DestroyLogFont(font);
    native_gui_ReleaseDC(dc);
    native_gui_SetInstantPaint(0);
}

static void player_slider(int window,unsigned wp,unsigned lp)
{
    unsigned value=wp>>16;
    if(lp==205 && MP3_MEDIA->audio_handle){
        if((unsigned short)wp==10){
            MP3_DRAG=2;
            player_feedback(window,value,1);
        }else{
            mp3_context c=MP3_MEDIA;
            int position=value*1000u;
            MP3_TIME(c)=position;
            int total=MP3_DURATION(c);
            if(position>=total && total>10000)MP3_TIME(c)=position-1000;
            c=MP3_MEDIA;
            int handle=c->audio_handle;
            native_audio_Seek(handle,(long)MP3_TIME(c),0);
            MP3_DRAG=0;
            player_status(window,0);
        }
    }else if(lp==206){
        if((unsigned short)wp==10){
            MP3_DRAG=1;
            MP3_VOL(MP3_MEDIA)=value;
            player_feedback(window,value,0);
            native_settings_SetSecondaryVolume(RM_B((unsigned)MP3_MEDIA+0x430u),0);
        }else{
            mp3_context c=MP3_MEDIA;
            MP3_VOL(c)=value;
            native_settings_SetSecondaryVolume(RM_B((unsigned)c+0x430u),0);
            player_status(window,0);
            MP3_DRAG=0;
        }
    }
}

static void player_resume(int window,mp3_context c)
{
    c->modal_key_seen=0;
    MP3_DRAG=0;
    if(c->audio_handle){
        native_audio_status status;
        native_runtime_memset((unsigned)&status,0,sizeof status);
        if(native_audio_GetStatus(MP3_MEDIA->audio_handle,&status)==1){
            player_set_range(&status);
            SettingsSlider *s=MP3_UI->seek;
            s->Enable(s);
        }else native_gui_SendMessage(window,0x824,0,0);
    }else{
        c=MP3_MEDIA;
        MP3_TIME(c)=0;
        MP3_DURATION(c)=0;
        SettingsSlider *s=MP3_UI->seek;
        s->SetRange(s,0,256,1);
        s=MP3_UI->seek;
        s->SetPos(s,0);
        s=MP3_UI->seek;
        s->Disable(s);
    }
    unsigned volume=native_settings_SecondaryVolumePercent();
    MP3_VOL(MP3_MEDIA)=volume;
    SettingsSlider *s=MP3_UI->volume;
    s->SetPos(s,volume);
    unsigned overlay=MP3_UI->popover;
    if(overlay)native_gui_PostMessage(overlay,0x66,0,0);
    unsigned secondary=MP3_SECONDARY;
    if(secondary)native_gui_PostMessage(secondary,0x66,0,0);
    c=MP3_MEDIA;
    mp3_node head=c->head;
    int index=native_mp3_PositionOf(head,c->current);
    if(index>=0)native_gui_PostMessage(MP3_UI->list,0xf186,index,0);
    native_gui_InvalidateRect(window,0,1);
}

static void player_tick(int window)
{
    if(!(unsigned char)native_gui_power_ModalWaitActive()){
        mp3_context c=MP3_MEDIA;
        if(c->modal_key_seen){
            player_resume(window,c);
            return;
        }
    }
    mp3_context c=MP3_MEDIA;
    if(!c->audio_handle || c->stop_pending)return;
    native_audio_status status;
    native_runtime_memset((unsigned)&status,0,sizeof status);
    native_audio_GetStatus(MP3_MEDIA->audio_handle,&status);
    MP3_TIME(MP3_MEDIA)=status.CurrentTime;
    unsigned drag=MP3_DRAG;
    if(drag!=2){
        SettingsSlider *s=MP3_UI->seek;
        int position=(int)native_runtime_map_divide(status.CurrentTime,1000);
        s->SetPos(s,position);
        drag=MP3_DRAG;
    }
    player_status(window,drag ? 2 : 1);
}

static void player_close(int window,unsigned wp)
{
    native_gui_KillTimer(window,0);
    mp3_context c=MP3_MEDIA;
    if(c->audio_handle){
        if(wp!=0xff && !c->stop_pending && c->playback_mode!=4){
            int count=native_mp3_CountNodes(c->head);
            MP3_MEDIA->node_count=count>0 ? (unsigned)count : 1u;
            c=MP3_MEDIA;
            c->state=1;
            native_audio_SetCallBack(c->audio_handle,1,0);
        }else{
            native_mp3_Stop(MP3_MEDIA->audio_handle);
            c=MP3_MEDIA;
            c->stop_pending=1;
            MP3_DURATION(c)=0;
            MP3_TIME(c)=0;
            c->audio_handle=0;
        }
    }
    c=MP3_MEDIA;
    if(c->playback_mode==4)c->playback_mode=0;
    mp3_config *cfg=MP3_CFG;
    if(cfg){
        if(!cfg->list_path[0]){
            native_runtime_strcpy((unsigned)cfg,MP3_PANEL(default_list));
            RM_B(BBK_MP3_CONFIG_CHANGED_BASE)=1;
        }
        if(RM_B(BBK_MP3_RUNTIME_CHANGED_ADDR)==1){
            c=MP3_MEDIA;
            mp3_node head=c->head,current=c->current;
            native_mp3_SavePlaylist(head,current,MP3_CFG);
        }
        int changed=RM_B(BBK_MP3_CONFIG_CHANGED_BASE)!=0;
        if(!changed){
            cfg=MP3_CFG;
            unsigned eq=cfg->eq;
            c=MP3_MEDIA;
            changed=eq!=MP3_EQ(c) || cfg->mode!=c->playback_mode;
        }
        if(changed){
            cfg=MP3_CFG;
            cfg->eq=RM_B((unsigned)MP3_MEDIA+0x42cu);
            cfg=MP3_CFG;
            cfg->mode=RM_B((unsigned)MP3_MEDIA+0x428u);
            native_mp3_WriteSettings(MP3_PATH,MP3_CFG);
            c=MP3_MEDIA;
        }
    }else c=MP3_MEDIA;
    if(c->state!=1){
        mp3_node head=c->head;
        if(head){
            head=native_mp3_FreeList(head);
            MP3_MEDIA->head=head;
        }
    }
    cfg=MP3_CFG;
    if(cfg){
        native_runtime_free((unsigned)cfg);
        MP3_CFG=0;
    }
    TextLogFont *font=MP3_FONT;
    if(font){
        native_gui_DestroyLogFont(font);
        MP3_FONT=0;
    }
    unsigned overlay=MP3_UI->popover;
    if(overlay){
        native_gui_DestroyControl(overlay);
        MP3_UI->popover=0;
    }
    unsigned list=MP3_UI->list;
    if(list){
        native_gui_DestroyControl(list);
        MP3_UI->list=0;
    }
    SettingsSlider *s=MP3_UI->volume;
    if(s)s->Destroy(s);
    s=MP3_UI->seek;
    if(s)s->Destroy(s);
    unsigned secondary=MP3_SECONDARY;
    if(secondary)native_gui_SendMessage(secondary,0x66,0,0);
    native_gui_DestroyMainWindow(window);
    native_gui_PostQuitMessage(window);
    MP3_UI->window=0;
}

RM_FN(native_mp3_WindowProc)
int native_mp3_WindowProc(int window,int msg,unsigned wp,unsigned lp)
{
    if(msg==0x60)player_create(window);
    else if(msg==0xb1)player_paint(window);
    else if(msg==0x10)MP3_KEYDOWN=1;
    else if(msg==0x12)player_key_up(window,wp);
    else if(msg==0x120)player_notify(window,wp);
    else if(msg==1){
        MP3_DOWN->x=(short)lp;
        MP3_DOWN->y=(short)(lp>>16);
        MP3_PRESSED=1;
        native_mp3_PaintButton(window,MP3_DOWN,0);
    }else if(msg==0x50 && !wp){
        native_mp3_PaintButton(window,MP3_DOWN,1);
        MP3_PRESSED=0;
        MP3_DOWN->y=0;
        MP3_DOWN->x=0;
    }else if(msg==2)player_release(window,lp);
    else if(msg==0x42)player_slider(window,wp,lp);
    else if(msg>=0x823 && msg<=0x826)native_mp3_Command(window,msg,wp,lp);
    else if(msg==0x144 && !(unsigned short)wp)player_tick(window);
    else if(msg==0x66)player_close(window,wp);
    return native_gui_DefaultMainWinProc(window,msg,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_mp3_WindowProc),native_proc4),
               "factory MP3 window ABI");
