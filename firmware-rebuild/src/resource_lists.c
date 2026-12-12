/* SPDX-License-Identifier: Apache-2.0 - original list order and path policy. */
#include "resource_manager_abi.h"
static unsigned at_root(unsigned path)
{return !native_runtime_strcmp(path,0x2232198)||!native_runtime_strcmp(path,0x2231ff4);}
static void add_item(unsigned position,unsigned text)
{native_gui_SendMessage(RM_W(0x2307790),0xf180,position,text);}
static void reset_countdowns(void)
{native_resource_ResetAutoPowerCountdown();native_resource_ResetBacklightCountdown();}

RM_FN(native_resource_CountEntries)
void native_resource_CountEntries(unsigned path)
{
    struct ffblk entry;char pattern[600];
    RM_W(0x2307c44)=0;RM_W(0x2307c48)=0;
    RM_FORMAT((unsigned)pattern,0x2231f10,path);
    for(unsigned pass=0;pass<2;++pass){
        /* Only the handle is initialized. FindClose reads it even when
         * FindFirst's normalized-path allocation fails before writing it. */
        entry.ff_reserved=0;
        int status=native_fs_findfirst(pattern,pass?7:22,&entry);
        while(!status){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length<=590)++RM_W(pass?0x2307c48:0x2307c44);
            status=native_fs_findnext(&entry);
        }
        native_fs_findclose(&entry);
    }
}

RM_FN(native_resource_PopulateList)
void native_resource_PopulateList(unsigned path)
{
    struct ffblk entry;char pattern[600],name[600],display[600];unsigned position=0;
    RM_FORMAT((unsigned)pattern,0x2231f10,path);
    if(!at_root(path))add_item(position++,0x2232130);
    entry.ff_reserved=0;int status=native_fs_findfirst(pattern,22,&entry);
    while(!status){
        unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
        length+=native_runtime_strlen(path);
        if(length<=590){
            name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
            RM_FORMAT((unsigned)display,0x22321f4,(unsigned)name);
            add_item(position++,(unsigned)display);
        }
        reset_countdowns();status=native_fs_findnext(&entry);
    }
    reset_countdowns();native_fs_findclose(&entry);
    entry.ff_reserved=0;status=native_fs_findfirst(pattern,7,&entry);unsigned first=1;
    while(!status){
        /* The first entry is intentionally not subjected to the later
         * exact hidden/system attribute exclusions. */
        if(first||(entry.ff_attrib!=2 && entry.ff_attrib!=4)){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length<=590){
                name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
                RM_FORMAT((unsigned)display,0x22321fc,(unsigned)name);
                add_item(position++,(unsigned)display);
            }
        }
        first=0;reset_countdowns();status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
}

RM_FN(native_resource_PopulateAndSelect)
unsigned native_resource_PopulateAndSelect(unsigned path,unsigned selected_name)
{
    struct ffblk entry;char pattern[600],name[600],display[600];unsigned position=0,serial=0,selected=0;name[0]=0;
    /* Native's selected slot is never initialized when no matching file is
     * found. The final safe C returns deterministic zero in that case;
     * those observations are kept separate from factory return equivalence. */
    RM_FORMAT((unsigned)pattern,0x2231f10,path);
    if(!at_root(path)){add_item(position++,0x2232130);serial=1;}
    entry.ff_reserved=0;int status=native_fs_findfirst(pattern,22,&entry);
    while(!status){
        unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
        length+=native_runtime_strlen(path);
        if(length<=590){
            name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
            RM_FORMAT((unsigned)display,0x22321f4,(unsigned)name);
            add_item(position++,(unsigned)display);++serial;
        }
        status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
    entry.ff_reserved=0;status=native_fs_findfirst(pattern,7,&entry);unsigned first=1;
    while(!status){
        unsigned eligible=1;
        if(!first && (entry.ff_attrib==2||entry.ff_attrib==4))eligible=0;
        if(eligible){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length<=590){
                unsigned compare_name;
                if(!first && entry.ff_attrib==16){
                    RM_FORMAT((unsigned)display,0x22321f4,(unsigned)entry.ff_name);
                    compare_name=(unsigned)name;
                }else{
                    name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
                    RM_FORMAT((unsigned)display,0x22321fc,(unsigned)name);
                    compare_name=(unsigned)name;
                }
                if(!native_runtime_strcmp(compare_name,selected_name))selected=serial;
                add_item(position++,(unsigned)display);++serial;
            }
        }
        first=0;status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);return selected;
}

RM_FN(native_resource_DestinationExists)
unsigned native_resource_DestinationExists(unsigned path,unsigned name)
{
    unsigned length=native_runtime_strlen(path);length+=native_runtime_strlen(name);
    if(length>590)return 1;
    char full[600];struct ffblk entry;
    RM_FORMAT((unsigned)full,0x2231fb4,path,name);
    struct u_FAT_FILE *file=native_fs_fopen(full,(const char*)0x2232020);
    if(file){native_fs_fclose(file);return 1;}
    entry.ff_reserved=0;int status=native_fs_findfirst(full,7,&entry);
    native_fs_findclose(&entry);return !status;
}

RM_FN(native_resource_Navigate)
void native_resource_Navigate(unsigned window,unsigned name)
{
    if(!name)return;
    unsigned length;
    if(RM_B(name)=='[' && RM_B(name+native_runtime_strlen(name)-1u)==']'){
        unsigned depth=RM_W(0x2307d44);
        if((int)depth<=59){
            unsigned selected=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
            depth=RM_W(0x2307d44);RM_W(0x2307c54+depth*4u)=selected;
        }
        RM_W(0x2307d44)=depth+1u;
        length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(name);
        if(length>589){RM_MESSAGE_BOX(window,0x2232200,0x2231f34,0x100000);return;}
        native_runtime_strcat(0x23072dc,name+1u);
        length=native_runtime_strlen(0x23072dc);RM_B(0x23072dc+length-1u)=0;
        native_runtime_strcat(0x23072dc,0x2231f54);
        native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);
        native_gui_SendMessage(RM_W(0x2307fa4),0x134,1,0x23072dc);
        native_gui_SetFocus(RM_W(0x2307790));
        RM_W(0x2307c50)=at_root(0x23072dc);native_resource_PopulateList(0x23072dc);
        native_gui_SendMessage(RM_W(0x2307790),0xf186,0,0);return;
    }
    if(native_runtime_strcmp(name,0x2232130))return;
    length=native_runtime_strlen(0x23072dc);
    unsigned cursor=length+RM_W(0x223220c);
    if(cursor && RM_B(cursor)){
        while(cursor && RM_B(cursor) && RM_B(cursor)!='\\')--cursor;
        if(cursor && RM_B(cursor))RM_B(cursor+1u)=0;
    }
    native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);
    native_gui_SendMessage(RM_W(0x2307fa4),0x134,1,0x23072dc);
    native_gui_SetFocus(RM_W(0x2307790));
    RM_W(0x2307c50)=at_root(0x23072dc);native_resource_PopulateList(0x23072dc);
    unsigned depth=RM_W(0x2307d44);
    if((int)depth>60)native_gui_SendMessage(RM_W(0x2307790),0xf186,0,0);
    else if((int)depth>0)native_gui_SendMessage(RM_W(0x2307790),0xf186,RM_W(0x2307c54+(depth-1u)*4u),0);
    else return;
    RM_W(0x2307d44)=RM_W(0x2307d44)-1u;
}
