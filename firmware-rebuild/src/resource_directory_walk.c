/* SPDX-License-Identifier: Apache-2.0 - factory bounded directory walks. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "native_resource_limits.h"
static void walk_frame(volatile DC *dc,unsigned iteration)
{
    static const unsigned frames[4]={BBK_FILES_IMAGE(busy0),BBK_FILES_IMAGE(busy1),BBK_FILES_IMAGE(busy2),BBK_FILES_IMAGE(busy3)};
    native_gui_SetInstantPaint(1);
    if(!(iteration&1u))RM_DRAW_BITMAP((unsigned)dc,70,80,16,16,frames[(iteration>>1)&3u]);
    native_gui_SetInstantPaint(0);
}
RM_FN(native_resource_ScanDirectoryCounts)
void native_resource_ScanDirectoryCounts(unsigned window,unsigned path,unsigned *out_directories,unsigned *out_files)
{
    volatile DC *dc=native_gui_BeginPaint(window);unsigned directories=0,files=0;
    unsigned patterns[RM_WALK_SLOTS],entries[RM_WALK_SLOTS];char child[RM_PATH_BYTES];
    native_fs_chdir((const char*)path);
    native_runtime_memset((unsigned)entries,0,sizeof(entries));native_runtime_memset((unsigned)patterns,0,sizeof(patterns));
    unsigned char depth=0;unsigned enter=1;int status=0;
    for(;;){
        if(enter){
            if(entries[depth])native_runtime_free(entries[depth]);
            entries[depth]=native_runtime_malloc(sizeof(struct ffblk));if(!entries[depth])break;
            if(patterns[depth])native_runtime_free(patterns[depth]);
            patterns[depth]=native_runtime_malloc(RM_PATH_BYTES);if(!patterns[depth])break;
            /* getcwd/FindFirst can fail before writing their private outputs.
             * Keep those legal resource/media paths defined in final C. */
            RM_B(patterns[depth])=0;
            native_fs_getcwd((char*)patterns[depth],RM_PATH_BYTES);
            native_runtime_strcat(patterns[depth],native_runtime_strcmp(patterns[depth],BBK_FILES_TEXT(separator))?BBK_FILES_TEXT(directory_glob):BBK_FILES_TEXT(all_files));
            struct ffblk *entry=(struct ffblk*)entries[depth];entry->ff_reserved=0;
            int found=native_fs_findfirst((const char*)patterns[depth],RM_FIND_FILES,entry);
            while(!(unsigned char)found){++files;found=native_fs_findnext(entry);}
            native_fs_findclose(entry);entry->ff_reserved=0;
            status=native_fs_findfirst((const char*)patterns[depth],RM_FIND_DIRECTORIES,entry);enter=0;
        }
        struct ffblk *entry=(struct ffblk*)entries[depth];
        if(!(unsigned char)status){
            if(depth <= RM_WALK_LAST_PARENT){
                unsigned length=native_runtime_strlen(patterns[depth]);
                unsigned name_length=native_runtime_strlen((unsigned)entry->ff_name);
                /* Native copies a long on-media LFN past its600-byte local
                 * and saved parameter slots before chdir can reject it.
                 * Keep that unsupported descendant bounded in final C. */
                if(length>=3u && length-3u+name_length<sizeof(child)){
                    native_runtime_strcpy((unsigned)child,patterns[depth]);
                    native_runtime_strcpy((unsigned)child+length-3u,(unsigned)entry->ff_name);
                    if(!native_fs_chdir(child)){
                        depth=(unsigned char)(depth+1u);if(depth >= RM_WALK_SLOTS)break;enter=1;continue;
                    }
                }
            }
            status=native_fs_findnext(entry);continue;
        }
        native_fs_findclose(entry);
        unsigned length=native_runtime_strlen(patterns[depth]);RM_B(patterns[depth]+length-3u)=0;
        ++directories;walk_frame(dc,directories);
        native_runtime_free(patterns[depth]);patterns[depth]=0;
        if(!depth)break;
        --depth;
        /* The original passes the parent's still-wildcard-bearing string.
         * Its status is ignored; do not silently replace it with a clean path. */
        native_fs_chdir((const char*)patterns[depth]);
        status=native_fs_findnext((struct ffblk*)entries[depth]);
    }
    /* Exact native cleanup bound: index59 is deliberately not visited. */
    for(unsigned i=0;i <= RM_WALK_LAST_PARENT;++i)if(entries[i])native_runtime_free(entries[i]);
    for(unsigned i=0;i <= RM_WALK_LAST_PARENT;++i)if(patterns[i])native_runtime_free(patterns[i]);
    if(!native_runtime_strcmp(path,BBK_FILES_TEXT(root_lower))||!native_runtime_strcmp(path,BBK_FILES_TEXT(root_upper)))if(files)--files;
    if(directories)--directories;
    *(volatile unsigned*)out_directories=directories;*(volatile unsigned*)out_files=files;
    native_fs_chdir((const char*)BBK_FILES_TEXT(root_upper));native_gui_EndPaint(window,dc);
}

RM_FN(native_resource_DeleteDirectory)
void native_resource_DeleteDirectory(unsigned window,unsigned path)
{
    volatile DC *dc=native_gui_BeginPaint(window);unsigned progress=0;
    unsigned slots=native_runtime_malloc(RM_WALK_INDEX_BYTES),pool=native_runtime_malloc(RM_WALK_PATH_POOL_BYTES);
    struct ffblk entry;char prefix[RM_PATH_BYTES],full[RM_PATH_BYTES];short depth=0;
    if(!slots||!pool){RM_MESSAGE_BOX(window,BBK_FILES_TEXT(no_memory),BBK_FILES_TEXT(notice),0x100000);goto cleanup;}
    for(short i=0;i < RM_WALK_SLOTS;++i)RM_W(slots+(unsigned)i*sizeof(unsigned))=pool+(unsigned)i*RM_PATH_BYTES;
    RM_FORMAT(RM_W(slots),BBK_FILES_TEXT(concat),path,BBK_FILES_TEXT(directory_glob));
    for(;;){
        unsigned pattern=RM_W(slots+(unsigned)depth*sizeof(unsigned));entry.ff_reserved=0;
        int status=native_fs_findfirst((const char*)pattern,RM_FIND_DIRECTORIES,&entry);
        if(!status){
            if(depth > RM_REMOVE_LAST_PARENT){
                RM_MESSAGE_BOX(window,BBK_FILES_TEXT(delete_error),BBK_FILES_TEXT(notice),0x100000);native_fs_findclose(&entry);goto cleanup;
            }
            ++depth;unsigned next=RM_W(slots+(unsigned)depth*sizeof(unsigned));RM_B(next)=0;
            native_runtime_strcat(next,pattern);unsigned length=native_runtime_strlen(next);RM_B(next+length-3u)=0;
            native_runtime_strcat(next,(unsigned)entry.ff_name);native_runtime_strcat(next,BBK_FILES_TEXT(directory_glob));
            native_fs_findclose(&entry);continue;
        }
        entry.ff_reserved=0;status=native_fs_findfirst((const char*)pattern,RM_FIND_FILES,&entry);
        unsigned had_files=!status;
        if(had_files){
            prefix[0]=0;native_runtime_strcat((unsigned)prefix,pattern);
            unsigned length=native_runtime_strlen((unsigned)prefix);prefix[length-3u]=0;
            unsigned first=1;
            do{
                length=native_runtime_strlen((unsigned)prefix);length+=native_runtime_strlen((unsigned)entry.ff_name);
                if(length > RM_JOIN_LIMIT){
                    RM_MESSAGE_BOX(window,BBK_FILES_TEXT(delete_error),BBK_FILES_TEXT(notice),0x100000);native_fs_findclose(&entry);goto cleanup;
                }
                RM_FORMAT((unsigned)full,BBK_FILES_TEXT(concat),(unsigned)prefix,(unsigned)entry.ff_name);
                if(native_fs_access(full,2)){
                    RM_MESSAGE_BOX(window,BBK_FILES_TEXT(directory_busy),BBK_FILES_TEXT(notice),first?0:0x100000);goto cleanup;
                }
                if(native_fs_remove(full)==-1){RM_MESSAGE_BOX(window,BBK_FILES_TEXT(directory_busy),BBK_FILES_TEXT(notice),0x100000);goto cleanup;}
                first=0;status=native_fs_findnext(&entry);
            }while(!status);
            prefix[0]=0;native_runtime_strcat((unsigned)prefix,pattern);
            length=native_runtime_strlen((unsigned)prefix);prefix[length-4u]=0;
            native_fs_findclose(&entry);
            if(native_fs_rmdir(prefix)==-1){
                RM_MESSAGE_BOX(window,BBK_FILES_TEXT(delete_error),BBK_FILES_TEXT(notice),0x100000);native_fs_findclose(&entry);goto cleanup;
            }
        }else{
            unsigned length=native_runtime_strlen(pattern);RM_B(pattern+length-4u)=0;
            if(native_fs_rmdir((const char*)pattern)==-1){
                RM_MESSAGE_BOX(window,BBK_FILES_TEXT(delete_error),BBK_FILES_TEXT(notice),0x100000);native_fs_findclose(&entry);goto cleanup;
            }
            native_fs_findclose(&entry);
        }
        walk_frame(dc,progress++);
        if(!depth)break;
        --depth;
        /* The nonempty path closes again after decrementing depth. FindClose
         * zeroed the handle, so this is an observable errno18 operation. */
        if(had_files)native_fs_findclose(&entry);
    }
cleanup:
    if(slots)native_runtime_free(slots);if(pool)native_runtime_free(pool);
    native_gui_EndPaint(window,dc);
}
