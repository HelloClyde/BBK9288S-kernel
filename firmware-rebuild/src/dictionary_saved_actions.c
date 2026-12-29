/* SPDX-License-Identifier: Apache-2.0
 * Preview and saved-word editor. Existing data consists of ten 401-byte
 * lists. No new checks or different deletion/short-write policy are added.
 * As in the native code, the caller must supply a valid kind and position.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_history_storage.h"
#include "native_dictionary_viewer.h"
#include "fs_attributes_abi.h"
#define B(a) DICT_BYTE(a)
#define W(a) DICT_WORD(a)
enum { PREVIEW_FILE=BBK_DICT_TEXT_ROM(history_file), SAVED_FILE=BBK_DICT_TEXT_ROM(saved_file), READ_MODE=BBK_DICT_TEXT_ROM(history_read),
       WRITE_MODE=BBK_DICT_TEXT_ROM(history_write), CACHE_SIZE=sizeof(native_dictionary_history_cache),
       STRIDE=sizeof(native_dictionary_history_record) };
int native_dictionary_RunDeleteMenu(int);

static unsigned update_list(unsigned path,unsigned kind,unsigned row,int clear)
{
    kind=(unsigned char)kind;
    row=(unsigned char)row;
    if(!clear && row>99)return 255;
    struct u_FAT_FILE *file=native_fs_fopen((const char *)path,(const char *)READ_MODE);
    if(!file)return 255;
    unsigned cache=native_runtime_malloc(CACHE_SIZE);
    native_fs_fread((void *)cache,1,CACHE_SIZE,file);
    native_fs_fclose(file);
    unsigned base=cache+kind*STRIDE;
    if(clear)B(base)=0;
    else{
        unsigned char count=(unsigned char)(B(base)-1u);
        B(base)=count;
        unsigned start=base+1u+row*4u;
        /* Match the forward native copy over overlapping byte records. */
        native_runtime_memcpy(start,start+4,4u*(count-row));
    }
    file=native_fs_fopen((const char *)path,(const char *)WRITE_MODE);
    native_fs_fwrite((const void *)cache,1,CACHE_SIZE,file);
    native_runtime_free(cache);
    native_fs_fclose(file);
    return 1;
}

DICT_FN(native_dictionary_HistoryRemove)
unsigned native_dictionary_HistoryRemove(unsigned kind,unsigned row)
{return update_list(PREVIEW_FILE,kind,row,0);}
DICT_FN(native_dictionary_HistoryClear)
unsigned native_dictionary_HistoryClear(unsigned kind)
{return update_list(PREVIEW_FILE,kind,0,1);}
DICT_FN(native_dictionary_SavedRemove)
unsigned native_dictionary_SavedRemove(unsigned kind,unsigned row)
{return update_list(SAVED_FILE,kind,row,0);}
DICT_FN(native_dictionary_SavedClear)
unsigned native_dictionary_SavedClear(unsigned kind)
{return update_list(SAVED_FILE,kind,0,1);}

DICT_FN(dictionary_query_DeleteHistory)
int dictionary_query_DeleteHistory(unsigned row,unsigned raw_history)
{
    unsigned history=(unsigned char)raw_history;
    native_dictionary_RunDeleteMenu((int)DICT_WINDOW);
    unsigned snapshot=W(BBK_DICT_TEXT_RAM(snapshot));
    if(snapshot){
        native_dictionary_RestoreSnapshot(snapshot);
        native_runtime_free(W(BBK_DICT_TEXT_RAM(snapshot)));
        W(BBK_DICT_TEXT_RAM(snapshot))=0;
    }
    if(!B(BBK_DICT_MENU_ADDR(delete_selected)))return 0;
    if(native_gui_MessageBox((int)DICT_WINDOW,(const signed char *)BBK_DICT_ERRORS_ROM(remove_all),
                             (const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x102)==6){
        if(history)native_dictionary_HistoryClear(DICT_KIND);
        else native_dictionary_SavedClear(DICT_KIND);
    }else if(native_gui_MessageBox((int)DICT_WINDOW,(const signed char *)BBK_DICT_ERRORS_ROM(remove_one),
                                   (const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x102)==6){
        unsigned result=history ? native_dictionary_HistoryRemove(DICT_KIND,(unsigned char)row)
                                : native_dictionary_SavedRemove(DICT_KIND,(unsigned char)row);
        if((unsigned char)result==255)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(remove_failed));
    }
    return 1;
}

static void notice(unsigned text)
{
    native_gui_MessageBox(0,(const signed char *)text,(const signed char *)BBK_DICT_TEXT_ROM(notice),0x100000);
}

DICT_FN(native_dictionary_StoreViewerWord)
unsigned native_dictionary_StoreViewerWord(int parent,unsigned raw_kind,unsigned row)
{
    (void)parent;
    unsigned kind=(unsigned char)raw_kind;
    struct u_FAT_FILE *file=native_fs_fopen((const char *)SAVED_FILE,(const char *)READ_MODE);
    if(file){
        native_fs_fseek(file,0,2);
        long size=native_fs_ftell(file);
        native_fs_fseek(file,0,0);
        if(size<CACHE_SIZE){
            native_fs_fclose(file);
            native_fs_remove((const char *)SAVED_FILE);
            file=0;
        }
    }
    if(!file){
        struct diskfree_t space;
        native_fs_get_free(0,&space);
        unsigned bytes=space.avail_clusters*space.sectors_per_cluster;
        bytes*=space.bytes_per_sector;
        if(bytes<=0x100d){notice(BBK_DICT_TEXT_ROM(memory_error));return 255;}
        unsigned fresh=native_runtime_malloc(CACHE_SIZE);
        if(!fresh){native_runtime_free(fresh);return 255;}
        native_runtime_memset(fresh,0,CACHE_SIZE);
        unsigned base=fresh+kind*STRIDE;
        B(base)=(unsigned char)(B(base)+1u);
        native_runtime_memcpy(base+1,(unsigned)&row,4);
        file=native_fs_fopen((const char *)SAVED_FILE,(const char *)WRITE_MODE);
        if(!file){native_runtime_free(fresh);return 255;}
        if(native_fs_fwrite((const void *)fresh,1,CACHE_SIZE,file)==CACHE_SIZE)notice(BBK_DICT_TEXT_ROM(added));
        native_fs_fclose(file);
        native_runtime_free(fresh);
        return 1;
    }
    unsigned cache=native_runtime_malloc(CACHE_SIZE);
    native_runtime_memset(cache,0,CACHE_SIZE);
    native_fs_fread((void *)cache,1,CACHE_SIZE,file);
    native_fs_fclose(file);
    unsigned base=cache+kind*STRIDE;
    unsigned count=B(base);
    if(count==100){
        notice(BBK_DICT_TEXT_ROM(saved_full));
        native_runtime_free(cache);
        return 255;
    }
    unsigned prior=native_runtime_malloc(count*4u);
    native_runtime_memcpy(prior,base+1,count*4u);
    for(unsigned i=0;i<count;++i){
        /* The native duplicate check uses strncpy, even for numeric rows. */
        unsigned previous;
        native_runtime_strncpy((unsigned)&previous,prior+4u*i,4);
        if(previous==row){
            notice(BBK_DICT_TEXT_ROM(duplicate));
            native_runtime_free(cache);
            native_runtime_free(prior);
            return 255;
        }
    }
    B(base)=(unsigned char)(B(base)+1u);
    native_runtime_memcpy(base+1,(unsigned)&row,4);
    native_runtime_memcpy(base+5,prior,count*4u);
    native_runtime_free(prior);
    file=native_fs_fopen((const char *)SAVED_FILE,(const char *)WRITE_MODE);
    if(!file){native_runtime_free(cache);return 255;}
    if(native_fs_fwrite((const void *)cache,1,CACHE_SIZE,file)==CACHE_SIZE)notice(BBK_DICT_TEXT_ROM(added));
    native_runtime_free(cache);
    native_fs_fclose(file);
    return 1;
}
