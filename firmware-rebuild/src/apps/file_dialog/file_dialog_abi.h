/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FILE_DIALOG_ABI_H
#define FILE_DIALOG_ABI_H
#ifdef FILE_DIALOG_USE_SDK_TYPES
typedef T_GUI_FileDlgFPath FileDialogPath;
typedef T_GUI_FileDlgInf FileDialogInfo;
#else
typedef struct tagFileDlgFPath {
    unsigned short len;
    char *FPath;
    struct tagFileDlgFPath *next;
} FileDialogPath;
typedef struct tagFileDlg {
    unsigned long num;
    unsigned int bOpenFileDlg;
    int dwFlags;
    unsigned char attrib;
    char *defualtDir;
    const char *filter;
    const char *ext;
    const char *fileName;
} FileDialogInfo;
#endif
_Static_assert(sizeof(FileDialogPath)==12,"SDK path node");
_Static_assert(__builtin_offsetof(FileDialogPath,FPath)==4,"SDK path pointer");
_Static_assert(__builtin_offsetof(FileDialogPath,next)==8,"SDK path next");
_Static_assert(sizeof(FileDialogInfo)==32,"SDK dialog information");
_Static_assert(__builtin_offsetof(FileDialogInfo,defualtDir)==16,"SDK default directory");
int native_gui_FileDialog(int,FileDialogInfo*);
void native_gui_FDlg_MemFree(FileDialogPath*);
int native_gui_FDlg_GetPathNameLen(const FileDialogPath*);
int native_gui_FDlg_GetPathName(char*,const FileDialogPath*);
int native_gui_FDlg_GetFileName(char*,const FileDialogPath*);
int native_gui_FDlg_GetFileExt(char*,const FileDialogPath*);
int native_gui_FDlg_GetFileTitle(char*,const FileDialogPath*);
int native_gui_FDlg_GetStatPosition(const FileDialogPath*);
int native_gui_FDlg_GetNextPathName(char*);
int native_gui_FDlg_GetNextPathNameLen(void);
const FileDialogPath *native_gui_FDlg_GetFPathHead(void);
void native_gui_FileDlgInit(void);
unsigned native_filedlg_CreatePathNode(unsigned);
unsigned native_filedlg_AppendPathNode(unsigned,unsigned);
unsigned native_filedlg_ClassifyPath(unsigned);
unsigned native_filedlg_Lowercase(unsigned);
int native_filedlg_MainProc(int,int,unsigned,unsigned);
int native_filedlg_NameProc(int,int,unsigned,unsigned);
int native_filedlg_RunNameDialog(unsigned,unsigned,unsigned);
unsigned native_filedlg_PrepareFilter(unsigned);
int native_filedlg_AccessPath(unsigned);
int native_filedlg_SyncSelectedNames(unsigned,unsigned);
int native_filedlg_CommitSelection(unsigned,FileDialogInfo*);
int native_filedlg_ScanDirectory(unsigned,FileDialogInfo*,unsigned char);
int native_filedlg_HandlePointer(unsigned,unsigned,unsigned,unsigned);
#endif
