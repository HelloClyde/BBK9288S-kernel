/* SPDX-License-Identifier: Apache-2.0
 * Account list dialog, two touch buttons and the stock record selection
 * policy. The original file format has ten slots including the owner. */
#include "native_user_dialogs.h"

#define LIST_HANDLE RM_W(0x22f8b18u)
#define OPEN_FILE RM_W(0x22f8b1cu)
#define LIST_FILE ((struct u_FAT_FILE *)OPEN_FILE)
#define TOP ((int)RM_W(0x22f8b20u))
#define BOTTOM ((int)RM_W(0x22f8b24u))
#define VISIBLE(i) RM_B(0x22f8b28u+(i))
#define VISIBLE_COUNT VISIBLE(10)
#define ORDER(i) RM_B(0x22f8b34u+(i))
#define OWNER_SLOT ORDER(9)
#define REMAINING ORDER(10)
#define DOWN_X RM_W(0x22f8b40u)
#define DOWN_Y RM_W(0x22f8b44u)
#define LOGIN_INDEX RM_W(USER_LOGIN+4u)
#define LEFT_X ((int)RM_W(0x221d108u))
#define RIGHT_X ((int)RM_W(0x221d118u))
#define USER_FILE ((const char *)0x221d144u)

int native_user_CheckHeader(void);
int native_user_CreateFile(int);
int native_user_ReorderRecords(const volatile unsigned char *);
int native_user_RemoveDataTree(const char *);

static void list_add(unsigned text)
{
    launcher_list_item item;
    item.flags=0;
    item.icon=0;
    item.position=0;
    item.string=text;
    native_gui_SendMessage(LIST_HANDLE,0xf180,0,(unsigned)&item);
}

/* Zero requests the dialog default procedure. Positive and negative
 * results below are returned directly by the factory window procedure. */
static int list_init(int window)
{
    RM_W(0x22f8b24u)=RM_W(0x221d114u)-26u;
    RM_W(0x22f8b20u)=RM_W(0x221d10cu)-26u;
    DOWN_Y=0;
    DOWN_X=0;
    native_runtime_memset(0x22f8b28u,0,11);
    native_runtime_memset(0x22f8b34u,0,11);
    OPEN_FILE=0;
    unsigned list=native_gui_GetDlgItem(window,130);
    LIST_HANDLE=list;
    if(!list){
        user_post_close(window,2,0);
        return 0;
    }
    int status=native_user_CheckHeader();
    if(status==-3)return status;
    if(status){
        status=native_user_CreateFile(1);
        if(status==-3)return status;
        if(status)return -1;
    }
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d17cu);
    OPEN_FILE=(unsigned)file;
    if(!file)return -3;
    native_user_file_header header;
    if(native_fs_fread(&header,sizeof header,1,LIST_FILE)!=1){
        native_fs_fclose(LIST_FILE);
        OPEN_FILE=0;
        user_post_close(window,2,0);
        return 0;
    }
    if(USER_ROLE==1 && header.count<=1){
        USER_NOTICE(native_gui_GetActiveWindow(),0x221d398u);
        user_post_close(window,2,0);
        native_fs_fclose(LIST_FILE);
        OPEN_FILE=0;
        return 0;
    }
    VISIBLE_COUNT=header.count;
    REMAINING=header.count;
    native_fs_fseek(LIST_FILE,(long)header.records_offset,0);
    unsigned next=0;
    native_user_row row;
    for(unsigned i=0;i<header.count;++i){
        if((long)native_fs_fread(&row,sizeof row,1,LIST_FILE)<=0){
            native_fs_fclose(LIST_FILE);
            OPEN_FILE=0;
            native_gui_SendMessage(window,0x66,2,0);
            break;
        }
        if(row.role==1){
            --VISIBLE_COUNT;
            OWNER_SLOT=i;
        }else{
            VISIBLE(next)=i;
            ORDER(next)=i;
            ++next;
            if(USER_ROLE==1)list_add((unsigned)row.name);
        }
    }
    file=LIST_FILE;
    if(file){
        native_fs_fclose(file);
        OPEN_FILE=0;
    }
    if(USER_ROLE)return 1;
    list_add(USER_NAME);
    return 0;
}

/* A release activates a button only if the press and release were both
 * inside it. The bottom edge is inclusive, the right edge exclusive. */
static void list_touch(int window,int msg,unsigned lp)
{
    if(msg==1){
        DOWN_X=(unsigned short)lp;
        DOWN_Y=lp>>16;
    }
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    int x=(int)DOWN_X;
    for(unsigned button=1;button<=2;++button){
        int left=button==1 ? LEFT_X : RIGHT_X;
        if(x<left)continue;
        int right=(int)RM_W(button==1 ? 0x221d110u : 0x221d120u);
        if(x<right){
            int y=(int)DOWN_Y;
            int top=TOP;
            if(y>=top && y<=BOTTOM){
                unsigned image=button==1 ? (msg==1 ? 0x221a090u : 0x2219fd4u)
                                         : (msg==1 ? 0x221a208u : 0x221a14cu);
                RM_DRAW_BITMAP(dc,left,top,0,0,image);
                if(msg==2){
                    int up_x=(unsigned short)lp,up_y=lp>>16;
                    if(up_x>=left && up_x<right && up_y>=TOP && up_y<=BOTTOM)
                        user_post_close(window,button,0);
                }
                break;
            }
        }
        if(button==1 && (msg==2 || x<right))x=(int)DOWN_X;
    }
    if(msg!=1){
        DOWN_Y=0;
        DOWN_X=0;
    }
    native_gui_SetInstantPaint(0);
    native_gui_EndPaint(window,dc);
}

static int list_apply(int window,int count)
{
    int confirmed=0,changed=0;
    for(int i=0;i<count;++i){
        if(native_gui_SendMessage(LIST_HANDLE,0xf1ab,i,0)!=1)continue;
        unsigned role=USER_ROLE;
        if(!role){
            if(RM_MESSAGE_BOX(native_gui_GetActiveWindow(),0x221d3acu,0x221d138u,2)!=6)
                return 2;
            unsigned owner=OWNER_SLOT;
            unsigned index=LOGIN_INDEX;
            if(owner<index)index=LOGIN_INDEX-1;
            VISIBLE(index)=0xff;
        }else if(role==1 && !confirmed){
            confirmed=1;
            if(RM_MESSAGE_BOX(window,0x221d3c4u,0x221d138u,2)!=6)break;
            /* The original marks this slot only on the confirmation branch.
             * Later selected entries still decrement the output count. */
            VISIBLE(i)=0xff;
        }
        --REMAINING;
        changed=1;
    }
    if(!changed)return 2;
    ORDER(0)=OWNER_SLOT;
    unsigned n=VISIBLE_COUNT;
    unsigned next=1;
    for(unsigned i=0;i<n;++i){
        if(VISIBLE(i)!=0xff){
            ORDER(next)=VISIBLE(i);
            ++next;
        }
    }
    if(native_user_ReorderRecords(&ORDER(0)))return 2;
    char name[12],path[520];
    for(unsigned i=0;i<VISIBLE_COUNT;++i){
        if(native_gui_SendMessage(LIST_HANDLE,0xf1ab,i,0)!=1)continue;
        native_gui_SendMessage(LIST_HANDLE,0xf189,i,(unsigned)name);
        native_runtime_memset((unsigned)path,0,sizeof path);
        native_runtime_strcpy((unsigned)path,0x221d3d4u);
        native_runtime_strcat((unsigned)path,(unsigned)name);
        native_runtime_strcat((unsigned)path,0x221d3e4u);
        if(native_user_RemoveDataTree(path)==-7)return 2;
    }
    return 1;
}

RM_FN(native_user_ListProc)
int native_user_ListProc(int window,int msg,unsigned wp,unsigned lp)
{
    if(msg==0x123){
        int result=list_init(window);
        if(result)return result;
    }else if(msg==0xb1){
        volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
        RM_DRAW_BITMAP(dc,LEFT_X,TOP,0,0,0x2219fd4u);
        RM_DRAW_BITMAP(dc,RIGHT_X,TOP,0,0,0x221a14cu);
        native_gui_EndPaint(window,dc);
        native_gui_UpdateWindow(window,0);
    }else if(msg==1 || msg==2 || (msg==0x50 && !wp)){
        list_touch(window,msg,lp);
    }else if(msg==0x10){
        if(wp==1)user_post_close(window,2,0);
        else if(wp==0x1c)native_gui_SendMessage(window,0x66,1,0);
    }else if(msg==0x7fd){
        native_gui_Help(window,(unsigned char *)0x221cdc4u);
    }else if(msg==0x66){
        if(!wp)wp=2;
        if(wp==1){
            int count=native_gui_SendMessage(LIST_HANDLE,0xf18b,0,0);
            if(count<=0){
                native_gui_SendMessage(window,0x66,2,0);
                return native_gui_DefaultDialogProc(window,msg,wp,lp);
            }
            wp=list_apply(window,count);
        }
        struct u_FAT_FILE *file=LIST_FILE;
        if(file)native_fs_fclose(file);
        native_gui_EndDialog(window,wp);
        return 0;
    }
    return native_gui_DefaultDialogProc(window,msg,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_user_ListProc),native_proc4),
               "factory account list dialog ABI");
