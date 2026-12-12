/* SPDX-License-Identifier: Apache-2.0
 * Downloaded launcher table: ten categories of thirty 820-byte records.
 * Ordinary valid resources retain the factory policy. Three explicitly
 * documented safety boundaries reject capacity overflow, truncated icon
 * ranges, and failed/unbounded resource reads instead of using old stack.
 */
#include "native_launcher.h"
static unsigned bounded_length(unsigned address,unsigned maximum)
{
    for(unsigned i=0;i<maximum;++i)if(!L_B(address+i))return i;
    return maximum;
}
static void capacity_warning(unsigned category)
{
    char caption[20],text[32];
    native_launcher_backend_format(L_ADDR(caption),0x21e5900,category+1u);
    native_launcher_backend_format(L_ADDR(text),0x21e5908,30);
    native_launcher_backend_MessageBox(0,L_ADDR(text),L_ADDR(caption),0);
}
LAUNCH_FN(native_launcher_scan_downloaded)
void native_launcher_scan_downloaded(void)
{
    L_W(0x2380798)=0;L_W(0x2380794)=0;
    for(unsigned i=0;i<10;++i)L_W(0x22e2ed8+i*4u)=0;
    char pattern[40];struct ffblk entry;
    unsigned char sectors[2048] __attribute__((aligned(4)));
    char type[5];
    native_runtime_memset(L_ADDR(&entry),0,sizeof(entry));
    native_runtime_strcpy(L_ADDR(pattern),0x21e5864);
    unsigned games=(unsigned char)native_launcher_backend_download_enabled();
    int status=native_fs_findfirst(pattern,0,&entry);
    while(status==0){
        native_runtime_memset(L_ADDR(sectors),0,2048);
        int read_status=native_fs_read_cluster(0,(unsigned short)entry.ff_StartLump,4,sectors);
        if(read_status==-1)goto next;
        unsigned available=(unsigned)entry.ff_fsize;
        if(available>2048)available=2048;
        if(available<256)goto next;
        native_runtime_memcpy(L_ADDR(type),L_ADDR(sectors)+12u,4);type[4]=0;
        unsigned category=10,special=0;
        static const unsigned names[10]={0x21e5878,0x21e5880,0x21e5888,0x21e5890,0x21e58b0,
                                        0x21e58b8,0x21e58c0,0x21e58e0,0x21e58e8,0x21e58f8};
        for(unsigned i=0;i<10;++i){
            if(native_runtime_strcmp(names[i],L_ADDR(type))==0){category=i;break;}
        }
        if(category==10){
            if(native_runtime_strcmp(0x21e5898,L_ADDR(type))==0 &&
               native_runtime_strcmp(L_ADDR(entry.ff_name),0x21e58a0)==0){category=3;special=8;}
            else if(native_runtime_strcmp(0x21e58c8,L_ADDR(type))==0 &&
                    native_runtime_strcmp(L_ADDR(entry.ff_name),0x21e58d0)==0){category=6;special=9;}
            else if(games && native_runtime_strcmp(0x21e58f0,L_ADDR(type))==0)category=8;
        }
        if(category==10)goto next;
        unsigned count_address=0x22e2ed8+category*4u;
        unsigned count=L_W(count_address);
        /* A special resource occupies eight/nine logical list positions.
         * Do not reserve a range that cannot fit the same thirty-slot bank. */
        if(count>=30 || (special && count>30u-special)){capacity_warning(category);goto next;}
        if(special){
            L_W(category==3?0x2380794:0x2380798)=1;
            L_W(category==3?0x238079c:0x23807a0)=count;
            count+=special-1u;L_W(count_address)=count;
        }
        unsigned filename=L_ADDR(entry.ff_name);
        if(bounded_length(filename,520)>=260u-13u)goto next;
        /* ExeFileHead.blk2.Title is eighty bytes; preserve its defined raw
         * copy even when it overwrites the beginning of filename[260]. */
        if(bounded_length(L_ADDR(sectors)+176u,80)==80)goto next;
        unsigned record=0x22a6de8+category*24600u+count*820u;
        native_runtime_strcpy(record+32u,0x21e5924);
        native_runtime_strcat(record+32u,filename);
        native_runtime_strcpy(record,L_ADDR(sectors)+176u);
        unsigned offset=L_W(L_ADDR(sectors)+136u),bytes=L_W(L_ADDR(sectors)+140u);
        if(available<528 || offset>available-528u || (int)bytes<528)goto next;
        native_runtime_memcpy(record+292u,L_ADDR(sectors)+offset,528);
        L_W(count_address)=L_W(count_address)+1u;
next:
        status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
    if(!L_W(0x23807f8)){
        native_launcher_filter_builtin();
        native_gui_PostMessage(L_W(0x238066c),0x83a,0,0);
    }else L_W(0x23807f8)=0;
}
