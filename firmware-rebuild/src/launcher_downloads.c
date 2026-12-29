/* SPDX-License-Identifier: Apache-2.0
 * Downloaded launcher table: ten categories of thirty 820-byte records.
 * Ordinary valid resources retain the factory policy. Three explicitly
 * documented safety boundaries reject capacity overflow, truncated icon
 * ranges, and failed/unbounded resource reads instead of using old stack.
 */
#include "native_launcher_commands.h"
#include "native_shell_windows.h"
#include "native_launcher_resources.h"
#include "native_launcher_catalog.h"
#include "native_launcher_row_layout.h"
#include "native_launcher_programs.h"
#include "native_resource_query.h"
#include "native_launcher_flow.h"

/* Directory scan reads four 512-byte sectors into a byte buffer. Use
 * the same field layout as the loader without changing the original
 * 32-bit icon reads or the checks against the directory file size. */
enum {
    SCAN_SECTOR_COUNT=4, SCAN_SECTOR_BYTES=512,
    SCAN_TYPE_BYTES=sizeof(((launcher_exe_header*)0)->first.type),
    SCAN_TITLE_BYTES=sizeof(((launcher_exe_header*)0)->second.title),
    SCAN_PATH_BYTES=sizeof(((launcher_download*)0)->filename),
    SCAN_ICON_BYTES=sizeof(((launcher_download*)0)->icon),
    SCAN_PREFIX_BYTES=13
};
#define SCAN_FIELD(field) (L_ADDR(sectors)+offsetof(launcher_exe_header,field))
_Static_assert(offsetof(launcher_exe_header,first.type)==12 &&
               offsetof(launcher_exe_header,second.big_icon_offset)==136 &&
               offsetof(launcher_exe_header,second.big_icon_size)==140 &&
               offsetof(launcher_exe_header,second.title)==176 &&
               SCAN_TYPE_BYTES==4 && SCAN_TITLE_BYTES==80,"BDA scan header fields");
_Static_assert(SCAN_PATH_BYTES==260 && SCAN_ICON_BYTES==528 &&
               SCAN_PREFIX_BYTES<sizeof(native_app_rom_launcher_files.program_dir),
               "download path and icon");
static unsigned bounded_length(unsigned address,unsigned maximum)
{
    for(unsigned i=0;i<maximum;++i)if(!L_B(address+i))return i;
    return maximum;
}
static void capacity_warning(unsigned category)
{
    char caption[20],text[32];
    native_format_sprintf_words(L_ADDR(caption),LAUNCH_TEXT(module),category+1u);
    native_format_sprintf_words(L_ADDR(text),LAUNCH_TEXT(limit),LAUNCHER_ROWS);
    native_gui_MessageBox(0,(const signed char*)text,(const signed char*)caption,0);
}
LAUNCH_FN(native_launcher_scan_downloaded)
void native_launcher_scan_downloaded(void)
{
    native_launcher_course_slots.course=0;native_launcher_course_slots.writing=0;
    for(unsigned i=0;i<LAUNCHER_CATEGORIES;++i)native_launcher_download_counts[i]=0;
    char pattern[40];struct ffblk entry;
    unsigned char sectors[SCAN_SECTOR_COUNT*SCAN_SECTOR_BYTES] __attribute__((aligned(4)));
    char type[SCAN_TYPE_BYTES+1];
    native_runtime_memset(L_ADDR(&entry),0,sizeof(entry));
    native_runtime_strcpy(L_ADDR(pattern),LAUNCH_TEXT(search));
    unsigned games=(unsigned char)native_resource_HasPermission();
    int status=native_fs_findfirst(pattern,0,&entry);
    while(status==0){
        native_runtime_memset(L_ADDR(sectors),0,sizeof(sectors));
        int read_status=native_fs_read_cluster(0,(unsigned short)entry.ff_StartLump,SCAN_SECTOR_COUNT,sectors);
        if(read_status==-1)goto next;
        unsigned available=(unsigned)entry.ff_fsize;
        if(available>sizeof(sectors))available=sizeof(sectors);
        if(available<sizeof(launcher_exe_header))goto next;
        native_runtime_memcpy(L_ADDR(type),SCAN_FIELD(first.type),SCAN_TYPE_BYTES);type[SCAN_TYPE_BYTES]=0;
        unsigned category=LAUNCHER_CATEGORIES,special=0;
        static const unsigned names[LAUNCHER_CATEGORIES]={LAUNCH_TEXT(listen),LAUNCH_TEXT(memorize),LAUNCH_TEXT(read),LAUNCH_TEXT(write),LAUNCH_TEXT(translate),
                                        LAUNCH_TEXT(dictionary),LAUNCH_TEXT(course),LAUNCH_TEXT(grammar),LAUNCH_TEXT(leisure),LAUNCH_TEXT(tools)};
        for(unsigned i=0;i<LAUNCHER_CATEGORIES;++i){
            if(native_runtime_strcmp(names[i],L_ADDR(type))==0){category=i;break;}
        }
        if(category==LAUNCHER_CATEGORIES){
            if(native_runtime_strcmp(LAUNCH_TEXT(composition),L_ADDR(type))==0 &&
               native_runtime_strcmp(L_ADDR(entry.ff_name),LAUNCH_TEXT(writer))==0){category=3;special=WRITING_ROWS;}
            else if(native_runtime_strcmp(LAUNCH_TEXT(huanggang),L_ADDR(type))==0 &&
                    native_runtime_strcmp(L_ADDR(entry.ff_name),LAUNCH_TEXT(course_file))==0){category=6;special=COURSE_ROWS;}
            else if(games && native_runtime_strcmp(LAUNCH_TEXT(game),L_ADDR(type))==0)category=8;
        }
        if(category==LAUNCHER_CATEGORIES)goto next;
        unsigned count_address=launcher_count_addr(category);
        unsigned count=L_W(count_address);
        /* A special resource occupies eight/nine logical list positions.
         * Do not reserve a range that cannot fit the same thirty-slot bank. */
        if(count>=LAUNCHER_ROWS || (special && count>LAUNCHER_ROWS-special)){capacity_warning(category);goto next;}
        if(special){
            if(category==3)native_launcher_course_slots.writing=1;
            else native_launcher_course_slots.course=1;
            if(category==3)native_launcher_course_slots.writing_first=count;
            else native_launcher_course_slots.course_first=count;
            count+=special-1u;L_W(count_address)=count;
        }
        unsigned filename=L_ADDR(entry.ff_name);
        if(bounded_length(filename,sizeof(entry.ff_name))>=SCAN_PATH_BYTES-SCAN_PREFIX_BYTES)goto next;
        /* ExeFileHead.blk2.Title is eighty bytes; preserve its defined raw
         * copy even when it overwrites the beginning of filename[260]. */
        if(bounded_length(SCAN_FIELD(second.title),SCAN_TITLE_BYTES)==SCAN_TITLE_BYTES)goto next;
        unsigned record=launcher_download_addr(category,count);
        native_runtime_strcpy(record+offsetof(launcher_download,filename),LAUNCH_TEXT(program_dir));
        native_runtime_strcat(record+offsetof(launcher_download,filename),filename);
        native_runtime_strcpy(record,SCAN_FIELD(second.title));
        unsigned offset=L_W(SCAN_FIELD(second.big_icon_offset));
        unsigned bytes=L_W(SCAN_FIELD(second.big_icon_size));
        if(available<SCAN_ICON_BYTES || offset>available-SCAN_ICON_BYTES || (int)bytes<SCAN_ICON_BYTES)goto next;
        native_runtime_memcpy(record+offsetof(launcher_download,icon),L_ADDR(sectors)+offset,SCAN_ICON_BYTES);
        L_W(count_address)=L_W(count_address)+1u;
next:
        status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
    if(!native_launcher_initial_scan){
        native_launcher_filter_builtin();
        native_gui_PostMessage(BBK_HOME_WINDOW,LAUNCHER_MSG_REFRESH_LIST,0,0);
    }else native_launcher_initial_scan=0;
}
