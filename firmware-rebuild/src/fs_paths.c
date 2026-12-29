/* SPDX-License-Identifier: Apache-2.0
 * Complete 0207823E..0207899E path/current-directory service family.
 * Byte ordering, DBCS threshold and native path-error side effects are kept.
 */
#include "native_fs_name_workspace.h"
#include "fs_path_abi.h"
static __attribute__((always_inline)) inline int separator(unsigned c)
{ return c=='\\'||c=='/'; }
static __attribute__((always_inline)) inline fs_addr cwd(int drive)
{ return native_boot_ram_storage.cwd_slots[(unsigned)drive]; }

FN(native_fs_path_join)
int native_fs_path_join(int drive,fs_addr input,fs_addr output)
{
    unsigned used=0,source=0,c;
    if(separator(BYTE(input))){
        do{
            c=BYTE(input+used);BYTE(output+used)=c;++used;
            if((int)used>FS_NAME_LAST_BYTE){BYTE(output)=0;native_fs_path_errno=FS_PATH_TOO_LONG;return -1;}
        }while(c);
        return 0;
    }
    if(BYTE(cwd(drive))){
        do{
            BYTE(output+used)=BYTE(cwd(drive)+used);++used;
            if((int)used>FS_NAME_LAST_BYTE){
                native_runtime_memset(cwd(drive),0,FS_NAME_DATA_BYTES);
                BYTE(cwd(drive))='\\';BYTE(cwd(drive)+1)=0;
                BYTE(output)=0;native_fs_path_errno=50;return -1;
            }
        }while(BYTE(cwd(drive)+used));
    }
    /* Native also reads output[-1] for an empty stored cwd. Inputs with no
     * mapped preceding byte are outside the memory-safe caller domain. */
    if(!separator(BYTE(output+used-1)))BYTE(output+used++)='\\';
    BYTE(output+used)=0;
    while(BYTE(input+source)){
        if(BYTE(input+source)=='.'){
            ++source;
            if(BYTE(input+source)=='.'){
                ++source;c=BYTE(input+source);
                if(separator(c)){
                    do{++source;c=BYTE(input+source);}while(separator(c));
                }else if(c){
                    BYTE(output)=0;native_fs_path_errno=51;return -1;
                }
                if((int)used<=1){BYTE(output)=0;native_fs_path_errno=51;return -1;}
                used-=2;
                while(!separator(BYTE(output+used)) && (int)used>0)--used;
                if(!BYTE(input+source)){
                    if(used)BYTE(output+used)=0;else BYTE(output+1)=0;
                    return 0;
                }
                ++used;BYTE(output+used)=0;
                continue;
            }
            /* A single trailing dot is rejected; only dot+separator skips. */
            if(!separator(BYTE(input+source))){BYTE(output)=0;native_fs_path_errno=51;return -1;}
            do{++source;c=BYTE(input+source);}while(separator(c));
            continue;
        }
        while((c=BYTE(input+source)) && !separator(c)){
            if(c>128){
                BYTE(output+used)=BYTE(input+source);
                BYTE(output+used+1)=BYTE(input+source+1);
                used+=2;source+=2;
            }else{
                BYTE(output+used)=BYTE(input+source);++used;++source;
            }
            if((int)used>FS_NAME_LAST_BYTE){BYTE(output)=0;native_fs_path_errno=FS_PATH_TOO_LONG;return -1;}
        }
        if(!BYTE(input+source)){BYTE(output+used)=0;return 0;}
        if(!separator(BYTE(input+source))){BYTE(output)=0;native_fs_path_errno=51;return -1;}
        BYTE(output+used)='\\';++used;++source;
    }
    BYTE(output+used)=0;return 0;
}

FN(native_fs_path_split_drive)
int native_fs_path_split_drive(fs_addr input,fs_addr output)
{
    int drive;
    while(BYTE(input)==' ')++input;
    if((signed char)BYTE(input+1)==':'){
        unsigned letter=BYTE(input);
        if(letter-'a'<=25)letter-=32;
        drive=(short)(letter-'A');input+=2;
        while((signed char)BYTE(input)==':')++input;
    }else{
        if(native_fs_current_drive==-1){BYTE(output)=0;native_fs_path_errno=8;return -1;}
        drive=(short)native_fs_current_drive;
    }
    if(native_fs_path_join(drive,input,output)==-1){BYTE(output)=0;return -1;}
    int last=(int)native_runtime_strlen(output);
    if(last<=0){BYTE(output)=0;return drive;}
    if(last>1)--last;
    while(separator((signed char)BYTE(output+(unsigned)last)))--last;
    /* For length one, native examines the existing terminator then writes
     * another at output+2. Preserve that observable additional byte. */
    BYTE(output+(unsigned)last+1)=0;
    return drive;
}

FN(native_fs_path_select_directory)
int native_fs_path_select_directory(int drive,fs_addr path)
{
    fs_path_stat_record information;
    native_fs_current_drive=drive;
    if(native_fs_stat((char*)path,&information)==-1){native_fs_current_drive=0;return -1;}
    if(!(information.st_mode&0x4000)){
        native_fs_path_errno=21;native_fs_current_drive=0;return -1;
    }
    return 0;
}
FN(native_fs_chdir_core)
int native_fs_chdir_core(fs_addr input)
{
    fs_addr normalized=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!normalized){native_fs_path_errno=1;return -1;}
    int drive=(short)native_fs_path_split_drive(input,normalized);
    if(drive!=-1){
        if(native_fs_path_select_directory(drive,normalized)!=-1){
            native_runtime_strcpy(cwd(drive),normalized);
            native_runtime_free(normalized);return 0;
        }
        native_fs_path_errno=51;
    }
    native_runtime_free(normalized);return -1;
}
FN(native_fs_chdir)
int native_fs_chdir(const char *text)
{
    fs_addr path=(fs_addr)text;
    if(!path)return -1;
    if(!(signed char)BYTE(path))return 0;
    native_fs_path_errno=0;return native_fs_chdir_core(path);
}

/* Load the volatile source slot after each write: output can overlap a cwd
 * buffer. getcwd follows the live current-drive global, getdcwd fixes its index.
 */
FN(native_fs_getcwd_core)
fs_addr native_fs_getcwd_core(fs_addr buffer,int maximum)
{
    unsigned count=0;int allocated=0;
    if(!buffer){
        allocated=1;buffer=native_runtime_malloc((unsigned)maximum);
        if(!buffer){native_fs_path_errno=1;return 0;}
    }
    while(BYTE(cwd(native_fs_current_drive)+count) && (int)count<=518 &&
          (int)count<(int)((unsigned)maximum-1)){
        BYTE(buffer+count)=BYTE(cwd(native_fs_current_drive)+count);++count;
    }
    BYTE(buffer+count)=0;
    if(BYTE(cwd(native_fs_current_drive)+count)){
        if(allocated)native_runtime_free(buffer);
        if((int)(count+1)>FS_NAME_LAST_BYTE)native_fs_path_errno=FS_PATH_TOO_LONG;
        else if((int)(count+1)>=maximum)native_fs_path_errno=53;
        else return buffer;
        return 0;
    }
    return buffer;
}
FN(native_fs_getcwd)
char *native_fs_getcwd(char *buffer,int maximum)
{ native_fs_path_errno=0;return (char*)native_fs_getcwd_core((fs_addr)buffer,maximum); }

FN(native_fs_getdcwd_core)
fs_addr native_fs_getdcwd_core(int drive,fs_addr buffer,int maximum)
{
    unsigned count=0;int allocated=0;
    int index=drive?drive-1:native_fs_current_drive;
    if(!buffer){
        allocated=1;buffer=native_runtime_malloc((unsigned)maximum);
        if(!buffer){native_fs_path_errno=1;return 0;}
    }
    while(BYTE(cwd(index)+count) && (int)count<=518 &&
          (int)count<(int)((unsigned)maximum-1)){
        BYTE(buffer+count)=BYTE(cwd(index)+count);++count;
    }
    BYTE(buffer+count)=0;
    if(BYTE(cwd(index)+count)){
        if(allocated)native_runtime_free(buffer);
        if((int)(count+1)>FS_NAME_LAST_BYTE)native_fs_path_errno=FS_PATH_TOO_LONG;
        else if((int)(count+1)>=maximum)native_fs_path_errno=53;
        else return buffer;
        return 0;
    }
    return buffer;
}
FN(native_fs_getdcwd)
char *native_fs_getdcwd(int drive,char *buffer,int maximum)
{
    if(drive<0 || !buffer)return 0;
    native_fs_path_errno=0;return (char*)native_fs_getdcwd_core(drive,(fs_addr)buffer,maximum);
}
FN(native_fs_getcwd2_core)
int native_fs_getcwd2_core(fs_addr buffer,int maximum)
{
    int required=(int)(native_runtime_strlen(cwd(native_fs_current_drive))+3);
    if(!buffer || maximum<required)return required;
    BYTE(buffer)=(fs_u8)native_fs_current_drive+'A';BYTE(buffer+1)=':';
    int count=2;
    while(BYTE(cwd(native_fs_current_drive)) && count<required){
        BYTE(buffer+(unsigned)count)=BYTE(cwd(native_fs_current_drive)+(unsigned)count-2);
        ++count;
        if(!BYTE(cwd(native_fs_current_drive)+(unsigned)count-2))break;
    }
    BYTE(buffer+(unsigned)count)=0;return required;
}
FN(native_fs_getcwd2)
int native_fs_getcwd2(char *buffer,int maximum)
{ native_fs_path_errno=0;return native_fs_getcwd2_core((fs_addr)buffer,maximum); }

/* No startup payload. The path, cache and mount routines initialize
 * these same slots as in the original. Use the consumer ABI exactly. */
__attribute__((used,aligned(4),section(".bss.native_fs_current_drive")))
__typeof__(native_fs_current_drive) native_fs_current_drive;
_Static_assert(sizeof(native_fs_current_drive)==4,"native_fs_current_drive RAM extent");
__attribute__((used,aligned(4),section(".bss.native_fs_path_errno")))
__typeof__(native_fs_path_errno) native_fs_path_errno;
_Static_assert(sizeof(native_fs_path_errno)==4,"native_fs_path_errno RAM extent");
