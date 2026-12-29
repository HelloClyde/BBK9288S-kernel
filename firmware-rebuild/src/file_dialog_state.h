/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FILE_DIALOG_STATE_H
#define NATIVE_FILE_DIALOG_STATE_H
#include "file_dialog_abi.h"
#include <stddef.h>
typedef struct {unsigned list,edit,directory_edit;} native_fd_controls;
typedef struct {unsigned selected,previous,x,y;} native_fd_action;
typedef struct {unsigned x,y,edit,list,text;} native_fd_name_dialog;
typedef struct {unsigned cursor,working,head;} native_fd_paths;
typedef struct {unsigned directories,files;} native_fd_counts;
/* These are the SDK's eight words as transferred to the local record.
 * Keep volatile word-level copies for the four pointer fields, and copy
 * only the attribute byte. Nothing writes the three SDK padding bytes. */
typedef union {
    FileDialogInfo sdk;
    struct {
        unsigned limit,open,flags;
        unsigned char attrib,reserved[3];
        unsigned directory,filter,extension,name;
    } words;
} native_fd_info;
_Static_assert(sizeof(native_fd_info)==sizeof(FileDialogInfo),"dialog SDK extent");
_Static_assert(offsetof(FileDialogInfo,num)==0 && offsetof(FileDialogInfo,bOpenFileDlg)==4 &&
               offsetof(FileDialogInfo,dwFlags)==8 && offsetof(FileDialogInfo,attrib)==12 &&
               offsetof(FileDialogInfo,filter)==20 && offsetof(FileDialogInfo,ext)==24 &&
               offsetof(FileDialogInfo,fileName)==28,"dialog SDK offsets");
_Static_assert(offsetof(native_fd_info,words.directory)==offsetof(FileDialogInfo,defualtDir) &&
               offsetof(native_fd_info,words.name)==offsetof(FileDialogInfo,fileName),"SDK pointer slots");
extern volatile native_fd_controls native_filedlg_Controls;
extern volatile unsigned char native_filedlg_EditBuffer[1024];
extern volatile unsigned char native_filedlg_ResetAfterBuffer;
extern volatile native_fd_action native_filedlg_Action;
extern volatile unsigned char native_filedlg_PointerDown;
extern volatile unsigned char native_filedlg_ReturnDown;
extern volatile unsigned char native_filedlg_AllowNotification;
extern volatile native_fd_name_dialog native_filedlg_NameDialog;
extern volatile unsigned char native_filedlg_Extensions[20][20];
extern volatile unsigned char native_filedlg_OriginalName[1024];
extern volatile native_fd_info native_filedlg_Info;
extern volatile unsigned native_filedlg_Request;
extern volatile native_fd_paths native_filedlg_Paths;
extern volatile native_fd_counts native_filedlg_Counts;
extern volatile unsigned short native_filedlg_FilterOffsets[50];
extern volatile unsigned native_filedlg_MultiSelect;
extern volatile unsigned native_filedlg_ResetAfterMode;
extern volatile unsigned native_filedlg_Directory;
extern volatile unsigned native_filedlg_DirectoryBytes;
extern volatile unsigned native_filedlg_ResetAfterBytes;
extern volatile unsigned native_filedlg_SelectedFiles;
extern volatile unsigned char native_filedlg_AwaitSecondClick;
extern volatile unsigned char native_filedlg_LastDirectory[1024];
extern volatile unsigned native_filedlg_FolderSuffix;
extern volatile unsigned native_filedlg_ListEnabled;

/* No object is allocated for this view. Unclaimed ranges are not zeroed,
 * linked, or attributed to FileDialog. Available storage ends at each next
 * observed slot. The 1024-byte name and directory extents are physical
 * spans, not new validation limits. Original variable indices use unsigned
 * address arithmetic so the pre-existing caller contracts remain intact. */
typedef struct {
    __typeof__(native_filedlg_Controls) Controls;
    __typeof__(native_filedlg_EditBuffer) EditBuffer;
    __typeof__(native_filedlg_ResetAfterBuffer) ResetAfterBuffer;
    unsigned char unclaimed_40d[3];
    __typeof__(native_filedlg_Action) Action;
    __typeof__(native_filedlg_PointerDown) PointerDown;
    __typeof__(native_filedlg_ReturnDown) ReturnDown;
    __typeof__(native_filedlg_AllowNotification) AllowNotification;
    unsigned char unclaimed_423[29];
    __typeof__(native_filedlg_NameDialog) NameDialog;
    unsigned char unclaimed_454[40];
    __typeof__(native_filedlg_Extensions) Extensions;
    __typeof__(native_filedlg_OriginalName) OriginalName;
    unsigned char unclaimed_a0c[12];
    __typeof__(native_filedlg_Info) Info;
    __typeof__(native_filedlg_Request) Request;
    __typeof__(native_filedlg_Paths) Paths;
    __typeof__(native_filedlg_Counts) Counts;
    __typeof__(native_filedlg_FilterOffsets) FilterOffsets;
    __typeof__(native_filedlg_MultiSelect) MultiSelect;
    __typeof__(native_filedlg_ResetAfterMode) ResetAfterMode;
    __typeof__(native_filedlg_Directory) Directory;
    __typeof__(native_filedlg_DirectoryBytes) DirectoryBytes;
    __typeof__(native_filedlg_ResetAfterBytes) ResetAfterBytes;
    __typeof__(native_filedlg_SelectedFiles) SelectedFiles;
    __typeof__(native_filedlg_AwaitSecondClick) AwaitSecondClick;
    unsigned char unclaimed_acd[3];
    __typeof__(native_filedlg_LastDirectory) LastDirectory;
    __typeof__(native_filedlg_FolderSuffix) FolderSuffix;
    __typeof__(native_filedlg_ListEnabled) ListEnabled;
} native_fd_ram_view;
#define FD_RAM (*(volatile native_fd_ram_view *)0x022f7630u)
#define FD_ADDRESS(member) ((unsigned)&FD_RAM.member)
_Static_assert(offsetof(native_fd_ram_view,Controls)==0,"Controls offset");
_Static_assert(offsetof(native_fd_ram_view,EditBuffer)==12,"EditBuffer offset");
_Static_assert(offsetof(native_fd_ram_view,ResetAfterBuffer)==1036,"ResetAfterBuffer offset");
_Static_assert(offsetof(native_fd_ram_view,Action)==1040,"Action offset");
_Static_assert(offsetof(native_fd_ram_view,PointerDown)==1056,"PointerDown offset");
_Static_assert(offsetof(native_fd_ram_view,ReturnDown)==1057,"ReturnDown offset");
_Static_assert(offsetof(native_fd_ram_view,AllowNotification)==1058,"AllowNotification offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog)==1088,"NameDialog offset");
_Static_assert(offsetof(native_fd_ram_view,Extensions)==1148,"Extensions offset");
_Static_assert(offsetof(native_fd_ram_view,OriginalName)==1548,"OriginalName offset");
_Static_assert(offsetof(native_fd_ram_view,Info)==2584,"Info offset");
_Static_assert(offsetof(native_fd_ram_view,Request)==2616,"Request offset");
_Static_assert(offsetof(native_fd_ram_view,Paths)==2620,"Paths offset");
_Static_assert(offsetof(native_fd_ram_view,Counts)==2632,"Counts offset");
_Static_assert(offsetof(native_fd_ram_view,FilterOffsets)==2640,"FilterOffsets offset");
_Static_assert(offsetof(native_fd_ram_view,MultiSelect)==2740,"MultiSelect offset");
_Static_assert(offsetof(native_fd_ram_view,ResetAfterMode)==2744,"ResetAfterMode offset");
_Static_assert(offsetof(native_fd_ram_view,Directory)==2748,"Directory offset");
_Static_assert(offsetof(native_fd_ram_view,DirectoryBytes)==2752,"DirectoryBytes offset");
_Static_assert(offsetof(native_fd_ram_view,ResetAfterBytes)==2756,"ResetAfterBytes offset");
_Static_assert(offsetof(native_fd_ram_view,SelectedFiles)==2760,"SelectedFiles offset");
_Static_assert(offsetof(native_fd_ram_view,AwaitSecondClick)==2764,"AwaitSecondClick offset");
_Static_assert(offsetof(native_fd_ram_view,LastDirectory)==2768,"LastDirectory offset");
_Static_assert(offsetof(native_fd_ram_view,FolderSuffix)==3792,"FolderSuffix offset");
_Static_assert(offsetof(native_fd_ram_view,ListEnabled)==3796,"ListEnabled offset");
_Static_assert(offsetof(native_fd_ram_view,Controls.list)==0,"Controls.list offset");
_Static_assert(offsetof(native_fd_ram_view,Controls.edit)==4,"Controls.edit offset");
_Static_assert(offsetof(native_fd_ram_view,Controls.directory_edit)==8,"Controls.directory_edit offset");
_Static_assert(offsetof(native_fd_ram_view,Action.selected)==1040,"Action.selected offset");
_Static_assert(offsetof(native_fd_ram_view,Action.previous)==1044,"Action.previous offset");
_Static_assert(offsetof(native_fd_ram_view,Action.x)==1048,"Action.x offset");
_Static_assert(offsetof(native_fd_ram_view,Action.y)==1052,"Action.y offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog.x)==1088,"NameDialog.x offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog.y)==1092,"NameDialog.y offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog.edit)==1096,"NameDialog.edit offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog.list)==1100,"NameDialog.list offset");
_Static_assert(offsetof(native_fd_ram_view,NameDialog.text)==1104,"NameDialog.text offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.limit)==2584,"Info.words.limit offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.open)==2588,"Info.words.open offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.flags)==2592,"Info.words.flags offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.attrib)==2596,"Info.words.attrib offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.directory)==2600,"Info.words.directory offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.filter)==2604,"Info.words.filter offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.extension)==2608,"Info.words.extension offset");
_Static_assert(offsetof(native_fd_ram_view,Info.words.name)==2612,"Info.words.name offset");
_Static_assert(offsetof(native_fd_ram_view,Paths.cursor)==2620,"Paths.cursor offset");
_Static_assert(offsetof(native_fd_ram_view,Paths.working)==2624,"Paths.working offset");
_Static_assert(offsetof(native_fd_ram_view,Paths.head)==2628,"Paths.head offset");
_Static_assert(offsetof(native_fd_ram_view,Counts.directories)==2632,"Counts.directories offset");
_Static_assert(offsetof(native_fd_ram_view,Counts.files)==2636,"Counts.files offset");
#endif
