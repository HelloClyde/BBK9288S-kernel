/* SPDX-License-Identifier: Apache-2.0 - clipboard and rename transaction. */
#include "resource_manager_abi.h"
static void selected_name(void)
{
    unsigned index=(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf188,0,0);
    RM_H(0x2307534)=index;
    native_gui_SendMessage(RM_W(0x2307790),0xf189,(unsigned)(short)index,0x2307538);
}
static unsigned bracketed(unsigned name)
{return RM_B(name)=='[' && RM_B(name+native_runtime_strlen(name)-1u)==']';}
static void warning(unsigned window,unsigned text)
{RM_MESSAGE_BOX(window,text,0x2231f34,0x100000);}

RM_FN(native_resource_StageClipboard)
void native_resource_StageClipboard(unsigned window)
{
    RM_B(0x23079ec)=0;RM_B(0x2307794)=0;selected_name();
    if(!native_runtime_strcmp(0x2307538,0x2232130))return;
    if(bracketed(0x2307538)){warning(window,0x2232134);return;}
    unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307538);
    if(length>590){warning(window,0x2232148);return;}
    RM_B(0x23079ec)=0;RM_B(0x2307794)=0;
    native_runtime_strcat(0x23079ec,0x23072dc);native_runtime_strcat(0x2307794,0x2307538);
    warning(window,0x2232154);
}

RM_FN(native_resource_RenameSelection)
void native_resource_RenameSelection(unsigned window)
{
    selected_name();
    if(!native_runtime_strcmp(0x2307538,0x2232130))return;
    if(bracketed(0x2307538)){warning(window,0x22322c0);return;}
    if(!native_runtime_strncmp(0x23072dc,0x2232038,8)||!native_runtime_strncmp(0x23072dc,0x2232044,8)){
        warning(window,0x22322d4);return;
    }
    char old_path[600],new_path[600];old_path[0]=0;
    native_runtime_strcat((unsigned)old_path,0x23072dc);native_runtime_strcat((unsigned)old_path,0x2307538);
    if(native_fs_access(old_path,2)){warning(window,0x22322fc);return;}
    if(RM_MESSAGE_BOX(window,0x2232320,0x2231f34,0x102)!=6)return;
    native_runtime_strcpy(0x2307d48,0x2307538);native_resource_RunRenameWindow();
    if(RM_B(0x2307fa0)!=1 || !native_runtime_strcmp(0x2307538,0x2307d48))return;
    unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307538);
    if(length>590){warning(window,0x223235c);return;}
    length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307d48);
    if(length>590){warning(window,0x223235c);return;}
    old_path[0]=0;native_runtime_strcat((unsigned)old_path,0x23072dc);native_runtime_strcat((unsigned)old_path,0x2307538);
    new_path[0]=0;native_runtime_strcat((unsigned)new_path,0x23072dc);native_runtime_strcat((unsigned)new_path,0x2307d48);
    if(native_fs_rename(old_path,new_path)==-1){warning(window,0x2232330);return;}
    native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);native_resource_PopulateList(0x23072dc);
    int count=(int)(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf18b,0,0);
    for(int i=0;i<count;++i){
        native_gui_SendMessage(RM_W(0x2307790),0xf189,(unsigned)i,(unsigned)old_path);
        if(!native_runtime_strcmp((unsigned)old_path,0x2307d48)){RM_H(0x2307534)=(unsigned)i;break;}
    }
    native_gui_SendMessage(RM_W(0x2307790),0xf186,(unsigned)(short)RM_H(0x2307534),0);
}

RM_FN(native_resource_DeleteSelection)
void native_resource_DeleteSelection(unsigned window)
{
    RM_W(0x2307020)=0;selected_name();
    if(!native_runtime_strcmp(0x2307538,0x2232130))return;
    char full[600],inner[600];unsigned directory=bracketed(0x2307538);
    if(directory){
        native_runtime_strcpy((unsigned)inner,0x2307538);
        unsigned closing=native_runtime_strrchr((unsigned)inner,']');RM_B(closing)=0;
        if(!native_runtime_strcmp((unsigned)inner+1,0x223219c) ||
           !native_runtime_strncmp(0x23072dc,0x2232038,8) || !native_runtime_strncmp(0x23072dc,0x2232044,8)){
            warning(window,0x22321a4);RM_B(closing)=']';return;
        }
    }else{
        if(!native_runtime_strncmp(0x23072dc,0x2232038,8)||!native_runtime_strncmp(0x23072dc,0x2232044,8)){
            warning(window,0x22321a4);return;
        }
        unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307538);
        if(length>590){warning(window,0x2232170);return;}
        full[0]=0;native_runtime_strcat((unsigned)full,0x23072dc);native_runtime_strcat((unsigned)full,0x2307538);
        if(native_fs_access(full,2)){warning(window,0x22321cc);return;}
    }
    if(RM_MESSAGE_BOX(window,0x22321e4,0x2231f34,0x102)!=6)return;
    if(directory){
        unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen((unsigned)inner+1);
        if(length>590){warning(window,0x2232170);return;}
        full[0]=0;native_runtime_strcat((unsigned)full,0x23072dc);native_runtime_strcat((unsigned)full,(unsigned)inner+1);
        native_resource_DeleteDirectory(window,(unsigned)full);
    }else if(native_fs_remove(full)==-1){warning(window,0x22321cc);return;}
    native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);native_resource_PopulateList(0x23072dc);
    int count=(int)(unsigned)native_gui_SendMessage(RM_W(0x2307790),0xf18b,0,0);
    if(!directory && RM_W(0x2307020))return;
    int selected=(short)RM_H(0x2307534);if(selected>=count)--selected;
    native_gui_SendMessage(RM_W(0x2307790),0xf186,(unsigned)selected,0);
}
