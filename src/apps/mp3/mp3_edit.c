/* SPDX-License-Identifier: Apache-2.0
 * Original playlist viewer and editor. Mode 0 previews an external list,
 * mode 1 edits it, and mode 2 edits the current player queue in place. */
#include "native_screen_layout.h"
#include "native_mp3_rom.h"
#include "native_mp3_menus.h"
#include "native_mp3_dialog_images.h"

#define EDIT_TITLE BBK_MP3_EDIT_TITLE_BASE
#define EDIT_LIST RM_W(BBK_MP3_EDIT_LIST_BASE)
#define EDIT_KIND RM_B(BBK_MP3_EDIT_KIND_BASE)
#define EDIT_BOTTOM RM_W(BBK_MP3_EDIT_BOTTOM_ADDR)
#define EDIT_TOP RM_W(BBK_MP3_EDIT_TOP_ADDR)
#define EDIT_X RM_W(BBK_MP3_EDIT_X_ADDR)
#define EDIT_Y RM_W(BBK_MP3_EDIT_Y_ADDR)
#define EDIT_TAIL (*(mp3_node volatile *)BBK_MP3_EDIT_TAIL_ADDR)
#define EDIT_HEAD (*(mp3_node volatile *)BBK_MP3_RUNTIME_EDIT_HEAD_ADDR)
_Static_assert(offsetof(native_gui_power_media_context_prefix,head)==0,"standalone list head ABI");
_Static_assert(offsetof(mp3_config,list_path)==0,"playlist filename prefix");

static void title_from_path(unsigned index)
{
    native_runtime_memset(EDIT_TITLE,0,1024);
    /* The loop decrements even on exhaustion. The stock fallback tests
     * index zero, not whether a separator was found. */
    while(index--){
        if(MP3_EDIT_PATH[index]==92){
            native_runtime_strcpy(EDIT_TITLE,MP3_LIST_CAPTION(parent_dir));
            native_runtime_strcpy(EDIT_TITLE+3u,(unsigned)MP3_EDIT_PATH+index+1u);
            break;
        }
    }
    if(!index){
        native_runtime_memset(EDIT_TITLE,0,1024);
        native_runtime_strcpy(EDIT_TITLE,(unsigned)MP3_EDIT_PATH);
    }
}

static void create_editor(int window)
{
    EDIT_TAIL=MP3_MEDIA->tail;
    EDIT_BOTTOM=RM_W(MP3_PANEL(buttons[0].bottom))-23u;
    EDIT_TOP=RM_W(MP3_PANEL(buttons[0].top))-23u;
    EDIT_LIST=0;
    EDIT_Y=0;
    EDIT_X=0;
    EDIT_KIND=native_gui_GetWindowAdditionalData(window);
    unsigned length=native_runtime_strlen((unsigned)MP3_EDIT_PATH);
    if(EDIT_KIND!=2)title_from_path(length);
    unsigned rect[4];
    native_gui_GetClientRect(window,rect);
    unsigned mode=EDIT_KIND;
    if(mode<=2){
        unsigned width=rect[2]-rect[0]+(mode==0);
        unsigned top=rect[1]+(mode==2 ? 0u : 20u);
        unsigned height=rect[3]-rect[1]-(mode==2 ? 20u : 40u);
        unsigned style=mode ? 0xc848d001u : 0xc8488001u;
        unsigned list=native_gui_CreateWindowEx(MP3_MESSAGE(list_class),0,style,0,202,rect[0],top,width,height,window,0);
        EDIT_LIST=list;
    }
    if(EDIT_LIST==~0u)native_gui_PostMessage(window,0x66,2,0);
    mode=EDIT_KIND;
    if(mode<=1){
        /* The playlist reader touches the head slot only, routing tail
         * updates to the global media context. Restore its tail here. */
        int result=native_mp3_ReadPlaylist((mp3_context)&EDIT_HEAD,MP3_EDIT_PATH,0);
        MP3_MEDIA->tail=EDIT_TAIL;
        if(result<0)goto error;
    }else if(mode==2)EDIT_HEAD=MP3_MEDIA->head;
    if(!EDIT_HEAD){
        mode=EDIT_KIND;
        if(mode<=2)
            RM_MESSAGE_BOX(native_gui_GetActiveWindow(),mode==2 ? MP3_MESSAGE(list_empty) : MP3_LIST_CAPTION(selection_empty),MP3_MESSAGE(alert),0x100000);
        native_gui_SendMessage(window,0x66,2,0);
        return;
    }
    unsigned index=0;
    mp3_node node=EDIT_HEAD;
    while(node){
        ++index;
        char line[1024];
        launcher_list_item row;
        native_runtime_memset((unsigned)line,0,sizeof line);
        unsigned n=0;
        if(!EDIT_KIND){
            native_runtime_sprintf(line,MP3_FMT(MP3_MESSAGE(number)),index);
            native_runtime_strcat((unsigned)line,MP3_LIST_CAPTION(dot));
            n=native_runtime_strlen((unsigned)line);
        }else if((unsigned)EDIT_KIND-1u<=1u){
            row.flags=1;
            row.icon=0;
            row.position=0;
            row.string=(unsigned)line;
        }
        if(native_mp3_BaseName((const char *)node->payload_address,line+n)==-1)goto error;
        if(!EDIT_KIND)native_gui_SendMessage(EDIT_LIST,0xf180,0,(unsigned)line);
        else if((unsigned)EDIT_KIND-1u<=1u)native_gui_SendMessage(EDIT_LIST,0xf180,0,(unsigned)&row);
        node=node->link8;
        if((int)native_gui_SendMessage(EDIT_LIST,0xf18b,0,0)>0)
            native_gui_SendMessage(EDIT_LIST,0xf186,0,0);
        native_gui_SetFocus(EDIT_LIST);
    }
    return;
error:
    native_gui_SendMessage(window,0x66,0xff,0);
}

/* Both buttons share the two-state resource pairs. A touch release
 * selects the same resource as WM_PAINT, via a different machine ABI. */
enum edit_feedback { EDIT_UP=0, EDIT_DOWN=1 };

static __attribute__((always_inline)) inline enum mp3_dialog_image edit_icon(unsigned mode,int button,
                                              enum mp3_dialog_image preview)
{
    return mode ? (button==1 ? MP3_DIALOG_ACCEPT : MP3_DIALOG_CANCEL) : preview;
}

static __attribute__((always_inline)) inline int edit_button_left(int button)
{
    unsigned index=(unsigned)(button-1);
    return RM_W(MP3_PANEL(buttons[0].left)+sizeof(struct Box)*index);
}

/* Only touches still use the public ABI with its inherited arguments. */
static __attribute__((noinline)) void edit_contact(int dc,unsigned mode,int button,
                                                   enum edit_feedback feedback)
{
    enum mp3_dialog_image preview=button==1 ? MP3_LIST_VIEW_FIRST : MP3_LIST_VIEW_SECOND;
    int x=edit_button_left(button);
    native_gui_DrawSkinImage(dc,x,EDIT_TOP,0,0,edit_icon(mode,button,preview)+feedback);
}

static void edit_repaint(int dc,unsigned mode,int button,enum mp3_dialog_image preview)
{
    if(mode>2)return;
    int x=edit_button_left(button);
    mp3_paint_dialog_image(dc,x,EDIT_TOP,edit_icon(mode,button,preview));
}

static void paint_editor(int window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    unsigned mode=EDIT_KIND;
    edit_repaint((int)dc,mode,1,MP3_LIST_VIEW_FIRST);
    edit_repaint((int)dc,mode,2,MP3_LIST_VIEW_SECOND);
    if(EDIT_KIND!=2)native_gui_TextOutLen((int)dc,0,0,(const signed char *)EDIT_TITLE,-1);
    native_gui_EndPaint(window,dc);
    native_gui_UpdateWindow(EDIT_LIST,1);
}
static int edit_button(int x,int y)
{
    for(int i=0;i<2;i++){
        unsigned rect=MP3_PANEL(buttons[0].left)+i*sizeof(struct Box);
        if(x>=(int)RM_W(rect) && x<(int)RM_W(rect+offsetof(struct Box,right)) && y>=(int)EDIT_TOP && y<=(int)EDIT_BOTTOM)
            return i+1;
    }
    return 0;
}
static void edit_touch(int window,int message,unsigned lp)
{
    if(message==1){
        EDIT_X=(unsigned short)lp;
        EDIT_Y=lp>>16;
    }
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    unsigned mode=EDIT_KIND;
    int button=edit_button(EDIT_X,EDIT_Y);
    if(button && mode<=2){
        edit_contact((int)dc,mode,button,message==1 ? EDIT_DOWN : EDIT_UP);
        if(message==2 && button==edit_button((unsigned short)lp,lp>>16)){
            native_gui_PostMessage(window,0x66,button,0);
            if(button==1)MP3_EDIT_AGAIN=1;
        }
    }
    if(message==0x50){
        EDIT_Y=0;
        EDIT_X=0;
    }
    native_gui_SetInstantPaint(0);
    native_gui_EndPaint(window,dc);
    if(message==2){
        EDIT_Y=0;
        EDIT_X=0;
    }
}

static void replace_active_list(mp3_node head,int selected)
{
    if(!EDIT_HEAD)MP3_MEDIA->tail=0;
    MP3_MEDIA->head=EDIT_HEAD;
    native_gui_SendMessage(MP3_UI->list,0xf184,0,0);
    int count=0;
    for(mp3_node node=head;node;node=node->link8){
        char line[1024];
        native_runtime_memset((unsigned)line,0,sizeof line);
        native_runtime_sprintf(line,MP3_FMT(MP3_MESSAGE(number)),count+1);
        unsigned n=native_runtime_strlen((unsigned)line);
        line[n++]='.';
        if(native_mp3_BaseName((const char *)node->payload_address,line+n)==-1)break;
        native_gui_SendMessage(MP3_UI->list,0xf180,0,(unsigned)line);
        ++count;
    }
    mp3_context c=MP3_MEDIA;
    mp3_node current=c->current;
    if(current){
        selected=native_mp3_PositionOf(c->head,current);
        if(selected<0)goto dirty;
    }else if(count<=0)goto dirty;
    else if(selected>=0){
        if(selected>=count)selected=count-1;
        mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,selected);
        MP3_MEDIA->current=node;
    }else{
        selected=0;
        c=MP3_MEDIA;
        c->current=c->head;
    }
    native_gui_SendMessage(MP3_UI->list,0xf186,selected,0);
dirty:
    MP3_CHANGED=1;
}

static void accept_editor(void)
{
    mp3_node volatile head=EDIT_HEAD;
    int changed=0;
    int selected=native_mp3_PositionOf(head,MP3_MEDIA->current);
    int count=native_gui_SendMessage(EDIT_LIST,0xf18b,0,0);
    if(count<=0)return;
    for(int i=0;i<count;){
        if(native_gui_SendMessage(EDIT_LIST,0xf1ab,i,0)){
            ++i;
            continue;
        }
        changed=1;
        mp3_node node=native_mp3_NodeAt(head,i);
        if((int)node<0){
            ++i;
            continue;
        }
        if(EDIT_KIND==2 && node==MP3_MEDIA->current){
            native_gui_PostMessage(MP3_UI->window,0x824,0xff,0);
            MP3_MEDIA->current=0;
            selected=i;
        }
        native_mp3_RemoveAt((mp3_context)&head,i);
        native_gui_SendMessage(EDIT_LIST,0xf182,i,0);
        --count;
    }
    EDIT_HEAD=head;
    if(!changed)return;
    if(EDIT_KIND==1)native_mp3_SavePlaylist(head,head,(mp3_config *)MP3_EDIT_PATH);
    else if(EDIT_KIND==2)replace_active_list(head,selected);
}
static void close_editor(int window,unsigned wp)
{
    if(!EDIT_KIND && wp==1)MP3_EDIT_AGAIN=1;
    else if((unsigned)EDIT_KIND-1u<=1u && wp==1)accept_editor();
    mp3_node head=EDIT_HEAD;
    if(head && EDIT_KIND<=1)native_mp3_FreeList(head);
    EDIT_HEAD=0;
    unsigned list=EDIT_LIST;
    if(list)native_gui_DestroyControl(list);
    native_gui_DestroyMainWindow(window);
    native_gui_PostQuitMessage(window);
}
RM_FN(native_mp3_EditProc)
int native_mp3_EditProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:create_editor(window);break;
    case 0xb1:paint_editor(window);break;
    case 0x10:
        if((unsigned short)wp==0x1c)native_gui_PostMessage(window,0x66,1,0);
        else if((unsigned short)wp==1)native_gui_PostMessage(window,0x66,2,0);
        else break;
        return 0;
    case 0x50:if(!wp)edit_touch(window,message,lp);break;
    case 1:case 2:edit_touch(window,message,lp);break;
    case 0x7fd:{
        unsigned mode=EDIT_KIND;
        if(mode==0)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_view_list));
        else if(mode==1)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_edit_list));
        else if(EDIT_KIND==2)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_edit_queue));
        break;
    }
    case 0x66:close_editor(window,wp);return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

RM_FN(native_mp3_OpenEdit)
int native_mp3_OpenEdit(int parent,const char *path,unsigned char mode)
{
    native_runtime_memset((unsigned)MP3_EDIT_PATH,0,1024);
    if(mode<=1){
        if(!native_runtime_strlen((unsigned)path))return -1;
        native_runtime_strcpy((unsigned)MP3_EDIT_PATH,(unsigned)path);
    }
    native_gui_main_create create;
    create.style=0x28000000u;
    create.exstyle=0;
    if(!mode)create.caption=MP3_LIST_CAPTION(view_list);
    else if(mode==1)create.caption=MP3_LIST_CAPTION(edit_list);
    else if(mode==2)create.caption=MP3_LIST_CAPTION(edit_queue);
    create.menu=0;
    create.icon=0;
    create.callback=native_mp3_EditProc;
    create.left=0;
    create.top=0;
    create.right=RM_W(BBK_SCREEN_WIDTH_ADDR);
    create.bottom=RM_W(BBK_SCREEN_HEIGHT_ADDR)-20u;
    create.background=native_gui_GetSysPixelIndex(15);
    create.additional_data=mode;
    create.host=parent;
    unsigned editor=native_gui_CreateMainWindow(&create);
    if(editor==~0u)return -2;
    native_message msg;
    while(native_gui_GetMessage(&msg,editor)){
        native_gui_TranslateMessage(&msg);
        native_gui_DispatchMessage(&msg);
    }
    native_gui_ThrowAwayMessages(editor);
    native_gui_MainWindowCleanup(editor);
    return 0;
}
