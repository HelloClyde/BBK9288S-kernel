/* SPDX-License-Identifier: Apache-2.0
 * Native path-chain ownership and SDK accessors. */
#include "native_file_windows.h"
#include "file_dialog_state.h"
#include "file_dialog_abi.h"
#include "native_runtime.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define NODE(a) ((volatile FileDialogPath*)(a))

FN(native_filedlg_CreatePathNode)
unsigned native_filedlg_CreatePathNode(unsigned path)
{
    if(!path)return (unsigned)-5;
    unsigned length=native_runtime_strlen(path);
    unsigned node=native_runtime_malloc(12);
    if(!node)return (unsigned)-2;
    unsigned copy=native_runtime_malloc(length+1u);
    NODE(node)->FPath=(char*)copy;
    if(!copy){native_runtime_free(node);return (unsigned)-2;}
    NODE(node)->len=(unsigned short)length;
    native_runtime_strcpy(copy,path);
    NODE(node)->next=0;
    return node;
}

FN(native_filedlg_AppendPathNode)
unsigned native_filedlg_AppendPathNode(unsigned head,unsigned node)
{
    if(!node)return (unsigned)-5;
    if(!head)return node;
    unsigned tail=head;
    while(NODE(tail)->next)tail=(unsigned)NODE(tail)->next;
    NODE(tail)->next=(FileDialogPath*)node;
    return head;
}

FN(native_gui_FDlg_MemFree)
void native_gui_FDlg_MemFree(FileDialogPath *head)
{
    if(!head)return;
    do {
        FileDialogPath *node=head;
        head=NODE((unsigned)node)->next;
        native_runtime_free((unsigned)NODE((unsigned)node)->FPath);
        native_runtime_free((unsigned)node);
    } while(head);
    FD_RAM.Paths.head=0;
}

FN(native_gui_FDlg_GetPathNameLen)
int native_gui_FDlg_GetPathNameLen(const FileDialogPath *head)
{return head?NODE((unsigned)head)->len:-1;}

FN(native_gui_FDlg_GetPathName)
int native_gui_FDlg_GetPathName(char *out,const FileDialogPath *head)
{
    if(!head||!out)return -1;
    native_runtime_strcpy((unsigned)out,(unsigned)NODE((unsigned)head)->FPath);
    return 0;
}

FN(native_gui_FDlg_GetFileName)
int native_gui_FDlg_GetFileName(char *out,const FileDialogPath *head)
{
    if(!head||!out)return -1;
    unsigned slash=native_runtime_strrchr((unsigned)NODE((unsigned)head)->FPath,92);
    if(!slash)return -1;
    native_runtime_strcpy((unsigned)out,slash+1u);
    return 0;
}

FN(native_gui_FDlg_GetFileExt)
int native_gui_FDlg_GetFileExt(char *out,const FileDialogPath *head)
{
    if(!head||!out)return -1;
    unsigned path=(unsigned)NODE((unsigned)head)->FPath;
    if(!*(volatile signed char*)path)return -1;
    unsigned short at=(unsigned short)(native_runtime_strlen(path)-1u);
    while(at!=65535u){
        if(*(volatile signed char*)(path+at)==46){
            native_runtime_strcpy((unsigned)out,path+at+1u);
            return 0;
        }
        at=(unsigned short)(at-1u);
    }
    return -1;
}

FN(native_gui_FDlg_GetFileTitle)
int native_gui_FDlg_GetFileTitle(char *out,const FileDialogPath *head)
{
    if(!head||!out)return -1;
    unsigned path=(unsigned)NODE((unsigned)head)->FPath;
    if(!*(volatile signed char*)path)return -1;
    unsigned slash=native_runtime_strrchr(path,92);
    if(!slash)return -1;
    unsigned file=slash+1u;
    if(!*(volatile signed char*)file)return -1;
    unsigned short at=(unsigned short)(native_runtime_strlen(file)-1u);
    while(at!=65535u){
        if(*(volatile signed char*)(file+at)==46){
            native_runtime_memcpy((unsigned)out,file,at);
            *(volatile unsigned char*)((unsigned)out+at)=0;
            return 0;
        }
        at=(unsigned short)(at-1u);
    }
    return -1;
}

FN(native_gui_FDlg_GetStatPosition)
int native_gui_FDlg_GetStatPosition(const FileDialogPath *head)
{
    if(!head)return -1;
    FD_RAM.Paths.cursor=(unsigned)head;
    return 0;
}

FN(native_gui_FDlg_GetNextPathName)
int native_gui_FDlg_GetNextPathName(char *out)
{
    if(!out||!FD_RAM.Paths.cursor)return -1;
    native_runtime_strcpy((unsigned)out,(unsigned)NODE(FD_RAM.Paths.cursor)->FPath);
    unsigned next=(unsigned)NODE(FD_RAM.Paths.cursor)->next;
    FD_RAM.Paths.cursor=next;
    return next?0:-1;
}

FN(native_gui_FDlg_GetNextPathNameLen)
int native_gui_FDlg_GetNextPathNameLen(void)
{unsigned at=FD_RAM.Paths.cursor;return at?NODE(at)->len:-1;}

FN(native_gui_FDlg_GetFPathHead)
const FileDialogPath *native_gui_FDlg_GetFPathHead(void)
{return (const FileDialogPath*)FD_RAM.Paths.head;}

FN(native_gui_FileDlgInit)
void native_gui_FileDlgInit(void){}

FN(native_filedlg_Lowercase)
unsigned native_filedlg_Lowercase(unsigned text)
{
    for(unsigned at=0;at<native_runtime_strlen(text);++at){
        unsigned value=*(volatile unsigned char*)(text+at);
        if((unsigned char)(value-65u)<=25u)
            *(volatile unsigned char*)(text+at)=(unsigned char)(value+32u);
    }
    return text;
}

FN(native_filedlg_ClassifyPath)
unsigned native_filedlg_ClassifyPath(unsigned path)
{
    /* Native NULL checks byte0, and still accepts a nonempty mapped string at
     * address0. Use the existing integer-address string provider for that
     * read, rather than introducing a C NULL-pointer load in this function. */
    unsigned length=native_runtime_strlen(path);
    if(!path && !length)return (unsigned)-5;
    unsigned copy=native_runtime_malloc(length+1u);
    if(!copy)return (unsigned)-2;
    FD_WINDOWS.parent_enabled=1;
    native_runtime_strcpy(copy,path);
    unsigned slash=native_runtime_strrchr(copy,92);
    if(slash){
        *(volatile unsigned char*)slash=0;
        if(!native_runtime_strrchr(copy,92)){
            native_runtime_free(copy);
            FD_WINDOWS.parent_enabled=0;
            return 1;
        }
    }
    native_runtime_free(copy);
    return 0;
}
