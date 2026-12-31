/* SPDX-License-Identifier: Apache-2.0
 * Original directory-first/filter-by-filter enumeration and progress updates. */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "file_dialog_controls.h"
#include "native_file_windows.h"
#include "file_dialog_state.h"
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "native_recovered_calls.h"
#include "fs_first_abi.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile unsigned short*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
#include "native_runtime_bytes.h"
extern volatile struct native_gui_device_context *native_gui_BeginPaint(unsigned);
extern void native_gui_EndPaint(unsigned,volatile struct native_gui_device_context*);
#include "native_gui_image_area.h"

typedef union {
    unsigned char bytes[1728];
    struct {
        unsigned outgoing[2];
        struct ffblk found;
        unsigned char extension[100],parent[1024];
        unsigned left,top,right,bottom,mode,list,directory_edit,filter_index;
        unsigned pattern,attributes,animation,selected,extension_pointer;
    } fields;
} ScanWorkingRecord;
_Static_assert(__builtin_offsetof(ScanWorkingRecord,fields.found)==8,"native FindData");
_Static_assert(__builtin_offsetof(ScanWorkingRecord,fields.extension)==0x228,"native extension offset");
_Static_assert(__builtin_offsetof(ScanWorkingRecord,fields.parent)==0x28c,"native parent text");
_Static_assert(__builtin_offsetof(ScanWorkingRecord,fields.left)==0x68c,"native spinner rectangle");
_Static_assert(sizeof(ScanWorkingRecord)==1728,"native scanner work object");

static unsigned half_toward_zero(unsigned value)
{return (unsigned)((int)(value+(value>>31))>>1);}

static void scan_animation(unsigned window,volatile ScanWorkingRecord *working)
{
    native_gui_SetInstantPaint(1);
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    unsigned animation=working->fields.animation;
    unsigned rounded=(animation+((animation>>31)?3u:0u))&~3u;
    unsigned remainder=animation-rounded;
    native_gui_PutImageArea((int)(unsigned)dc,(int)working->fields.left,(int)working->fields.top,
        (int)(working->fields.right-working->fields.left+1u),
        (int)(working->fields.bottom-working->fields.top+1u),
        (unsigned char*)WORD(FD_WINDOW_ADDR(scan_names)+remainder*4u));
    working->fields.animation=working->fields.animation+1u;
    native_gui_EndPaint(window,dc);
    native_gui_SetInstantPaint(0);
}

FN(native_filedlg_ScanDirectory)
int native_filedlg_ScanDirectory(unsigned window,FileDialogInfo *information,unsigned char mode)
{
    volatile ScanWorkingRecord working;
    unsigned object=(unsigned)&working;
    unsigned found=object+__builtin_offsetof(ScanWorkingRecord,fields.found);
    unsigned extension=object+__builtin_offsetof(ScanWorkingRecord,fields.extension);
    unsigned parent=object+__builtin_offsetof(ScanWorkingRecord,fields.parent);
    working.fields.mode=mode;
    working.fields.selected=0;working.fields.animation=0;
    unsigned center=(unsigned)FD_WINDOWS.fields[2].x+half_toward_zero((unsigned)FD_WINDOWS.fields[2].width);
    working.fields.left=center-8u;working.fields.right=center+7u;
    center=(unsigned)FD_WINDOWS.fields[2].y+half_toward_zero((unsigned)FD_WINDOWS.fields[2].height);
    working.fields.top=center-8u;working.fields.bottom=center+7u;
    FD_RAM.Counts.directories=0;FD_RAM.Counts.files=0;
    working.fields.attributes=information->attrib;
    unsigned length=native_runtime_strlen((unsigned)information->defualtDir);
    length=(unsigned short)(length+native_runtime_strlen((unsigned)information->filter)+4u);
    working.fields.pattern=native_runtime_malloc(length);
    if(!working.fields.pattern)return -2;
    native_runtime_memset(working.fields.pattern,0,length);
    working.fields.list=native_gui_GetDlgItem(window,FD_ID_FILES);
    working.fields.directory_edit=native_gui_GetDlgItem(window,FD_ID_DIRECTORY);
    if(FD_WINDOWS.path_kind){
        native_runtime_strcpy(parent,BBK_FD_ROM(root));BYTE(parent+3u)=0;
    }else{
        unsigned count=native_runtime_strlen((unsigned)information->defualtDir);
        unsigned trailing=0;
        /* Normal dialog paths have a trailing separator and a parent/root.
         * Native leaves this local untouched when that precondition is false.
         * Define that out-of-domain case as an empty edit, rather than read an
         * indeterminate C object. The strict oracle records the distinction. */
        BYTE(parent)=0;
        for(unsigned at=count-1u;at!=(unsigned)-1;--at){
            unsigned path=(unsigned)information->defualtDir;
            if(*(volatile signed char*)(path+at)!=92)continue;
            if(!trailing){trailing=1;continue;}
            native_runtime_strcpy(parent,path+at+1u);
            BYTE(parent+native_runtime_strlen(parent)-1u)=0;
            break;
        }
    }
    native_runtime_strcpy(working.fields.pattern,(unsigned)information->defualtDir);
    native_runtime_strcat(working.fields.pattern,BBK_FD_ROM(all_files));
    native_gui_SendMessage(working.fields.list,BBK_MSG_LB_RESETCONTENT,0,0);
    if(working.fields.attributes&16u){
        if(!native_fs_findfirst((const char*)working.fields.pattern,16,(struct ffblk*)found)){
            do{
                unsigned count=FD_RAM.Counts.directories;
                if(native_runtime_signed_divide(count,15) && !native_runtime_unsigned_remainder(count,10))
                    scan_animation(window,&working);
                FD_RAM.Counts.directories=FD_RAM.Counts.directories+1u;
                native_gui_SendMessage(working.fields.list,BBK_MSG_LB_ADDSTRING,0,
                    found+__builtin_offsetof(struct ffblk,ff_name));
            }while(!native_fs_findnext((struct ffblk*)found));
        }
        native_fs_findclose((struct ffblk*)found);
    }
    unsigned position=FD_RAM.Counts.directories;
    working.fields.filter_index=0;
    if(HALF(FD_ADDRESS(FilterOffsets[1]))!=65535u){
        working.fields.extension_pointer=extension;
        for(;;){
            unsigned directory_length=native_runtime_strlen((unsigned)information->defualtDir);
            BYTE(working.fields.pattern+directory_length)=0;
            if(FD_WINDOWS.filter_match==1)native_runtime_strcat(working.fields.pattern,BBK_FD_ROM(all_files));
            else{
                native_runtime_memset(working.fields.extension_pointer,0,100);
                unsigned index=working.fields.filter_index;
                unsigned start=HALF(FD_ADDRESS(FilterOffsets)+index*2u);
                unsigned end=HALF(FD_ADDRESS(FilterOffsets[1])+index*2u);
                native_runtime_memcpy(working.fields.extension_pointer,(unsigned)information->filter+start,end-start-1u);
                native_runtime_strcat(working.fields.pattern,working.fields.extension_pointer);
            }
            working.fields.filter_index=(unsigned char)(working.fields.filter_index+1u);
            working.fields.attributes=working.fields.attributes&0x27u;
            if(!native_fs_findfirst((const char*)working.fields.pattern,working.fields.attributes,(struct ffblk*)found)){
                do{
                    FD_RAM.Counts.files=FD_RAM.Counts.files+1u;
                    if(native_runtime_map_divide(position,15) && !native_runtime_signed_remainder(position,10))
                        scan_animation(window,&working);
                    if(information->fileName && !native_runtime_strcmp((unsigned)information->fileName,
                    found+__builtin_offsetof(struct ffblk,ff_name))){
                        working.fields.selected=position;
                        unsigned edit=native_gui_GetDlgItem(window,FD_ID_FILENAME);
                        native_gui_SendMessage(edit,BBK_MSG_SETTEXT,0,(unsigned)information->fileName);
                        information->fileName=0;
                    }
                    position=position+1u;
                    native_gui_SendMessage(working.fields.list,BBK_MSG_LB_ADDSTRING,0,
                    found+__builtin_offsetof(struct ffblk,ff_name));
                }while(!native_fs_findnext((struct ffblk*)found));
            }
            native_fs_findclose((struct ffblk*)found);
            if(FD_WINDOWS.filter_match==1)break;
            if(HALF(FD_ADDRESS(FilterOffsets[1])+working.fields.filter_index*2u)==65535u)break;
            if(working.fields.filter_index>49u)break;
        }
    }
    native_runtime_free(working.fields.pattern);
    if(information->fileName)information->fileName=0;
    if(working.fields.mode!=2){
        native_gui_SendMessage(working.fields.list,BBK_MSG_LB_SETCURSEL,working.fields.selected,0);
        native_gui_SetFocus(working.fields.list);
    }
    native_gui_SendMessage(working.fields.directory_edit,BBK_MSG_SETTEXT,0,parent);
    return 0;
}
