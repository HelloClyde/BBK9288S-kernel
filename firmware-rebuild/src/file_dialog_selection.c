/* SPDX-License-Identifier: Apache-2.0
 * Selected list entries are rendered into the filename edit using the
 * native count/limit checks and the original quote/space ordering. */
#include "native_gui_window_calls.h"
#include "native_file_panel_rom.h"
#include "native_file_windows.h"
#include "file_dialog_state.h"
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#include "native_gui_focus.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
#include "native_runtime_bytes.h"
extern volatile struct native_gui_device_context *native_gui_BeginPaint(unsigned);
extern void native_gui_EndPaint(unsigned,volatile struct native_gui_device_context*);
#include "native_gui_messagebox_api.h"
#include "native_gui_image_area.h"

FN(native_filedlg_SyncSelectedNames)
int native_filedlg_SyncSelectedNames(unsigned list,unsigned edit)
{
    unsigned length=0;
    unsigned selected=(unsigned)native_gui_SendMessage(list,0xf190,0,0);
    if(!selected){
        native_gui_SendMessage(edit,0x134,selected,BBK_FD_ROM(empty));
        FD_RAM.SelectedFiles=selected;
        return 0;
    }
    unsigned indices=native_runtime_malloc((selected+1u)*4u);
    if(!indices)return -2;
    native_runtime_memset(indices,0,(selected+1u)*4u);
    unsigned text=native_runtime_malloc(3000);
    if(!text){
        native_runtime_free(indices);
        native_gui_SendMessage(edit,0x134,0,BBK_FD_ROM(empty));
        FD_RAM.SelectedFiles=0;
        return -2;
    }
    native_runtime_memset(text,0,3000);
    if(selected==1){
        unsigned item=(unsigned)native_gui_SendMessage(list,0xf188,0,0);
        if(item>=FD_RAM.Counts.directories)native_gui_SendMessage(list,0xf189,item,text);
        native_gui_SendMessage(edit,0x134,0,text);
        native_gui_SendMessage(edit,0xf0da,0,0);
        native_runtime_free(indices);native_runtime_free(text);
        FD_RAM.SelectedFiles=0;
        return 0;
    }
    if((unsigned)native_gui_SendMessage(list,0xf191,selected,indices)!=selected){
        native_runtime_free(indices);native_runtime_free(text);
        native_gui_SendMessage(edit,0x134,0,BBK_FD_ROM(empty));
        FD_RAM.SelectedFiles=0;
        return -1;
    }
    unsigned files=0,item=0;
    if(WORD(indices)>=FD_RAM.Counts.directories){
        files=1;
        /* The factory increments before checking num, including this first
         * entry. A limit of1 therefore reaches finalization before copying. */
        if(FD_RAM.Info.words.limit && files>=FD_RAM.Info.words.limit)goto finish;
        goto copy_file;
    }
    for(;;){
        ++item;
        if(item>=selected)break;
        if(WORD(indices+item*4u)<FD_RAM.Counts.directories)continue;
        ++files;
        if(FD_RAM.Info.words.limit && files>=FD_RAM.Info.words.limit)break;
copy_file:
        BYTE(text+length)=34;++length;
        unsigned index=WORD(indices+item*4u);
        unsigned count=(unsigned)native_gui_SendMessage(list,0xf18a,index,0);
        native_gui_SendMessage(list,0xf189,index,text+length);
        length+=count;
        if(length+3u>2999u)break;
        BYTE(text+length)=34;++length;
        BYTE(text+length)=32;++length;
        BYTE(text+length)=0;
    }
finish:
    if(files==1){
        unsigned count=native_runtime_strlen(text);
        /* Raw heap addresses retain the observed native write even for the
         * empty limit1 string; no small C-array subobject is over-indexed. */
        BYTE(text+count-2u)=0;
        native_gui_SendMessage(edit,0x134,0,text+1u);
        FD_RAM.SelectedFiles=0;
    }else{
        FD_RAM.SelectedFiles=1;
        native_gui_SendMessage(edit,0x134,0,text);
    }
    native_runtime_free(text);native_runtime_free(indices);
    return 0;
}

/* The three native 1024-byte work areas are adjacent to the saved arguments.
 * Keep a whole-object byte view: native copies are not restricted to a smaller
 * array subobject, and their observable order must survive callback aliases. */
typedef union {
    unsigned char bytes[3112];
    struct {
        unsigned outgoing[4];
        unsigned char token[1024],path[1024],directory[1024];
        unsigned window,information,count,list,quote_state,iteration;
    } fields;
} CommitWorkingRecord;
_Static_assert(__builtin_offsetof(CommitWorkingRecord,fields.window)==0xc10,"native saved HWND");
_Static_assert(sizeof(CommitWorkingRecord)==3112,"native local object");

static void selection_warning(unsigned window,unsigned message,unsigned style)
{
    (void)native_gui_MessageBox((int)window,(const signed char*)message,
                                      (const signed char*)BBK_FD_ROM(notice),style);
}

FN(native_filedlg_CommitSelection)
int native_filedlg_CommitSelection(unsigned window,FileDialogInfo *information)
{
    volatile CommitWorkingRecord working;
    unsigned object=(unsigned)&working;
    unsigned token=object+0x10u,path=object+0x410u,directory=object+0x810u;
    working.fields.window=window;
    working.fields.information=(unsigned)information;
    FD_RAM.AwaitSecondClick=0;
    working.fields.list=native_gui_GetDlgItem(window,0x67);
    if(!working.fields.list)return -4;
    unsigned edit=native_gui_GetDlgItem(working.fields.window,0x65);
    if(!edit)return -4;
    unsigned input=native_runtime_malloc(3000);
    if(!input)return -2;
    native_runtime_memset(input,0,3000);
    native_gui_SendMessage(edit,0x133,3000,input);
    if(BYTE(input)){
        working.fields.quote_state=0;
        for(;;){
            native_runtime_memset(token,0,1024);
            unsigned opening=native_runtime_strchr(input,34);
            if(working.fields.quote_state==0 && !opening){
                native_runtime_strcpy(token,input);
                working.fields.quote_state=1;
            }else{
                if(!opening){native_runtime_free(input);return 2;}
                unsigned first=opening-input;
                BYTE(opening)=32;
                unsigned closing=native_runtime_strchr(input,34);
                if(!closing){native_runtime_free(input);return 2;}
                working.fields.quote_state=2;
                BYTE(closing)=32;
                native_runtime_memcpy(token,input+first+1u,closing-input-first-1u);
            }
            native_runtime_memset(path,0,1024);
            native_runtime_strcpy(path,(unsigned)((FileDialogInfo*)working.fields.information)->defualtDir);
            native_runtime_strcat(path,token);
            int exists=native_filedlg_AccessPath(path);
            if(exists==-1){
                if(((FileDialogInfo*)working.fields.information)->bOpenFileDlg==1){
                    selection_warning(working.fields.window,BBK_FD_ROM(missing),0x100000);
                    native_runtime_free(input);
                    unsigned head=FD_RAM.Paths.working;
                    if(head){native_gui_FDlg_MemFree((FileDialogPath*)head);FD_RAM.Paths.working=0;}
                    return 65534;
                }
            }else if(!((FileDialogInfo*)working.fields.information)->bOpenFileDlg){
                int reply=native_gui_MessageBox((int)working.fields.window,
                       (const signed char*)BBK_FD_ROM(overwrite),(const signed char*)BBK_FD_ROM(notice),2);
                if(reply!=6){native_runtime_free(input);return 65534;}
            }
            unsigned node=native_filedlg_CreatePathNode(path);
            if(node==(unsigned)-2){native_runtime_free(input);return -2;}
            if(node!=(unsigned)-5){
                unsigned head=native_filedlg_AppendPathNode(FD_RAM.Paths.working,node);
                if(head!=(unsigned)-5)FD_RAM.Paths.working=head;
            }
        }
    }
    native_runtime_memset(directory,0,1024);
    working.fields.count=(unsigned)native_gui_SendMessage(working.fields.list,0xf190,0,0);
    if((int)working.fields.count<=0){native_runtime_free(input);return 0;}
    unsigned indices=native_runtime_malloc((working.fields.count+1u)*4u);
    if(!indices){native_runtime_free(input);native_runtime_free(indices);return -2;}
    working.fields.count=(unsigned)native_gui_SendMessage(working.fields.list,0xf191,working.fields.count,indices);
    working.fields.iteration=0;
    while((int)working.fields.iteration<(int)working.fields.count){
        unsigned index=WORD(indices+working.fields.iteration*4u);
        if(index<FD_RAM.Counts.directories){
            native_gui_SendMessage(working.fields.list,0xf189,index,directory);
            unsigned length=native_runtime_strlen(directory);
            BYTE(directory+length)=92;
            length=native_runtime_strlen(directory);
            FD_RAM.DirectoryBytes=FD_RAM.DirectoryBytes+length;
            unsigned allocation=native_runtime_malloc(FD_RAM.DirectoryBytes);
            FD_RAM.Directory=allocation;
            if(!allocation){
                FD_RAM.DirectoryBytes=FD_RAM.DirectoryBytes-native_runtime_strlen(directory);
                native_runtime_free(input);native_runtime_free(indices);return -2;
            }
            native_runtime_strcpy(allocation,(unsigned)((FileDialogInfo*)working.fields.information)->defualtDir);
            native_runtime_strcat(FD_RAM.Directory,directory);
            native_runtime_free((unsigned)((FileDialogInfo*)working.fields.information)->defualtDir);
            ((FileDialogInfo*)working.fields.information)->defualtDir=(char*)FD_RAM.Directory;
            if((((FileDialogInfo*)working.fields.information)->dwFlags&2) && FD_RAM.MultiSelect){
                native_gui_ExcludeWindowStyle(working.fields.list,8);
                FD_RAM.MultiSelect=0;FD_RAM.ListEnabled=1;
                volatile struct native_gui_device_context *dc=native_gui_BeginPaint(working.fields.window);
                native_gui_PutSubImageArea((int)(unsigned)dc,(int)WORD(BBK_FD_BOUNDS(BBK_FD_TOGGLE)),
                    (int)WORD(BBK_FD_ROM(action_bounds[BBK_FD_TOGGLE][1])),(int)(WORD(BBK_FD_ROM(action_bounds[BBK_FD_TOGGLE][2]))-WORD(BBK_FD_BOUNDS(BBK_FD_TOGGLE))+1u),
                    (int)(WORD(BBK_FD_ROM(action_bounds[BBK_FD_TOGGLE][3]))-WORD(BBK_FD_ROM(action_bounds[BBK_FD_TOGGLE][1]))+1u),(unsigned char*)BBK_FD_IMAGE(multi),0,0);
                native_gui_EndPaint(working.fields.window,dc);
            }
            FD_WINDOWS.path_kind=native_filedlg_ClassifyPath((unsigned)((FileDialogInfo*)working.fields.information)->defualtDir);
            int result=native_filedlg_ScanDirectory(working.fields.window,(FileDialogInfo*)working.fields.information,0);
            native_runtime_free(indices);native_runtime_free(input);
            return result==-2?-2:1;
        }
        native_runtime_strcpy(directory,(unsigned)((FileDialogInfo*)working.fields.information)->defualtDir);
        unsigned length=native_runtime_strlen(directory);
        native_gui_SendMessage(working.fields.list,0xf189,index,directory+length);
        int exists=native_filedlg_AccessPath(directory);
        if(exists==-1){
            if(((FileDialogInfo*)working.fields.information)->bOpenFileDlg==1){
                selection_warning(working.fields.window,BBK_FD_ROM(missing),0x100000);
                native_runtime_free(indices);native_runtime_free(input);return 65534;
            }
        }else if(!((FileDialogInfo*)working.fields.information)->bOpenFileDlg){
            int reply=native_gui_MessageBox((int)working.fields.window,
                (const signed char*)BBK_FD_ROM(overwrite),(const signed char*)BBK_FD_ROM(notice),2);
            if(reply!=6){native_runtime_free(input);native_runtime_free(indices);return 65534;}
        }
        unsigned node=native_filedlg_CreatePathNode(directory);
        if(node==(unsigned)-5 || node==(unsigned)-2){
            native_runtime_free(input);native_runtime_free(indices);return -2;
        }
        unsigned head=native_filedlg_AppendPathNode(FD_RAM.Paths.working,node);
        if(head!=(unsigned)-5){
            FD_RAM.Paths.working=head;
            native_runtime_free(indices);native_runtime_free(input);return 2;
        }
        working.fields.iteration=(unsigned short)(working.fields.iteration+1u);
    }
    native_runtime_free(indices);native_runtime_free(input);return 1;
}
