/* SPDX-License-Identifier: Apache-2.0 - actual properties text and size policy. */
#include "resource_manager_abi.h"
#include "native_runtime_soft.h"
static void format_bytes(unsigned output,unsigned size,unsigned byte_format)
{
    if(size<=1023){RM_FORMAT(output,byte_format,size);return;}
    unsigned f;
    if((int)size>=0)f=native_soft_int_to_float((int)size);
    else{
        f=native_soft_int_to_float((int)((size>>1)|(size&1u)));
        f=native_soft_float_add(f,f);
    }
    f=native_soft_float_mul(f,size>0xfffffu?0x35800000:0x3a800000);
    union {unsigned long long bits;double value;} number;
    number.bits=native_soft_float_to_double(f);
    RM_FORMAT(output,size>0xfffffu?0x2231f9c:0x2231fa4,number.value);
}
static void append(unsigned destination,unsigned text)
{native_runtime_strcat(destination,text);}
static void label_bytes(unsigned summary,unsigned label,unsigned size,unsigned bytes_format,unsigned text,unsigned amount)
{
    format_bytes(amount,size,bytes_format);RM_FORMAT(text,0x2231fb4,label,amount);
    append(summary,text);
}
RM_FN(native_resource_PropertiesWindowProc)
int native_resource_PropertiesWindowProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x60:{
        unsigned width=RM_W(0x23806d4)-1u,height=RM_W(0x23806d8)-41u;
        unsigned edit=native_gui_CreateWindowEx(0x2231f18,0x2231f20,0x48182800,0,102,0,0,(int)width,(int)height,window,0);
        RM_W(0x2307fa8)=edit;if(edit==0xffffffffu)return edit;
        char selected[600],path[600],text[600],other[600],amount[40];char newline[3]={13,10,0};
        native_runtime_strcpy((unsigned)selected,0x2307538);
        unsigned summary=native_runtime_malloc(1350);
        if(!summary){
            RM_MESSAGE_BOX(window,0x2231f24,0x2231f34,0x100000);
            native_gui_SendMessage(window,0x66,0,0);break;
        }
        RM_B(summary)=0;unsigned name=(unsigned)selected;
        unsigned directory=selected[0]=='[' && selected[native_runtime_strlen(name)-1u]==']';
        if(directory){
            unsigned closing=native_runtime_strrchr(name,']');RM_B(closing)=0;++name;
            native_runtime_strcpy(summary,0x2231f40);append(summary,name);append(summary,(unsigned)newline);
            append(summary,0x2231f48);append(summary,(unsigned)newline);
            unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(name);
            if(length<=590){
                path[0]=0;append((unsigned)path,0x23072dc);append((unsigned)path,name);append((unsigned)path,0x2231f54);
                native_resource_CountEntries((unsigned)path);
            }
            RM_FORMAT((unsigned)text,0x2231f58,0x2231f60,RM_W(0x2307c44),0x2231f68);
            RM_FORMAT((unsigned)other,0x2231f58,0x2231f74,RM_W(0x2307c48),0x2231f7c);
            append(summary,(unsigned)text);append(summary,(unsigned)newline);append(summary,(unsigned)other);append(summary,(unsigned)newline);
            append(summary,0x2231f84);append(summary,0x23072dc);append(summary,(unsigned)newline);
        }else{
            native_runtime_strcpy(summary,0x2231f40);append(summary,name);append(summary,(unsigned)newline);
            append(summary,0x2231f8c);append(summary,(unsigned)newline);append(summary,0x2231f84);
            append(summary,0x23072dc);append(summary,(unsigned)newline);
            unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(name);unsigned size=0;
            if(length<=590){
                path[0]=0;append((unsigned)path,0x23072dc);append((unsigned)path,name);
                struct _stat stat;stat.st_mode=0;stat.st_size=0;
                if(native_fs_stat(path,&stat)==-1){
                    struct ffblk entry;entry.ff_fsize=0;
                    native_fs_findfirst(path,47,&entry);
                    struct u_FAT_FILE *file=native_fs_fopen(path,(const char*)0x2231f98);
                    if(file)native_fs_fclose(file);
                    size=(unsigned)entry.ff_fsize;
                    /* The native fallback does not close this iterator.
                     * Retain that resource lifetime, without reading an
                     * unwritten size when its allocation/I/O failed. */
                }else size=(unsigned)stat.st_size;
            }
            label_bytes(summary,0x2231fbc,size,0x2231fac,(unsigned)text,(unsigned)amount);
            append(summary,(unsigned)newline);
        }
        struct diskfree_t free={0,0,0,0};native_fs_get_free(0,&free);
        unsigned total=free.total_clusters*free.sectors_per_cluster*free.bytes_per_sector;
        unsigned available=free.avail_clusters*free.sectors_per_cluster*free.bytes_per_sector;
        unsigned used=total-available;
        label_bytes(summary,0x2231fd0,total,0x2231fc8,(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        label_bytes(summary,0x2231fdc,used,0x2231fc8,(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        label_bytes(summary,0x2231fe8,available,0x2231fc8,(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        if(!RM_W(0x2307fac)&&!RM_W(0x2307fb0)){
            native_resource_SetStandbyEnabled(0);
            native_resource_ScanDirectoryCounts(window,0x2231ff4,(unsigned*)0x2307fac,(unsigned*)0x2307fb0);
            native_resource_SetStandbyEnabled(1);
        }
        RM_FORMAT((unsigned)text,0x2231ff8,0x2232000,RM_W(0x2307fac));
        append(summary,(unsigned)text);append(summary,(unsigned)newline);
        RM_FORMAT((unsigned)text,0x2231ff8,0x223200c,RM_W(0x2307fb0));append(summary,(unsigned)text);
        native_gui_SendMessage(RM_W(0x2307fa8),0x134,1,summary);native_runtime_free(summary);
        native_gui_SetFocus(RM_W(0x2307fa8));break;
    }
    case 0x10:if(wp==1||wp==28)native_gui_SendMessage(window,0x66,0,0);break;
    case 0x7fd:RM_HELP(window,0x2231300);break;
    case 0x66:
        native_gui_DestroyControl(RM_W(0x2307fa8));native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
