/* SPDX-License-Identifier: Apache-2.0
 * Downloaded EDT directory, metadata ownership and original list policy.
 * EDT enumeration here does not validate or replace the dictionary engine.
 */
#include "native_screen_layout.h"
#include "native_download_state.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define DU32(a) (*(volatile unsigned*)(unsigned)(a))
#define DU8(a) (*(volatile unsigned char*)(unsigned)(a))
#define ADDR(p) ((unsigned)(p))
#define MAIN DU32(BBK_EDT_PARENT)
#define LIST DU32(BBK_EDT_CONTROL(list))
#define OWN_FONT (*(TextLogFont*volatile*)BBK_EDT_CONTROL(font))
#define COUNT DU8(BBK_EDT_DISPLAY(count))
#define INDEX DU8(BBK_EDT_SELECT(index))
#define LOCKED DU8(BBK_EDT_LOCK)
#define NUMBER DU32(BBK_EDT_SELECT(words))
#define FILESIZE DU32(BBK_EDT_SELECT(bytes))
#define NUMBER_TEXT ((unsigned char*)BBK_EDT_DISPLAY(number_text))
#define SIZE_TEXT ((unsigned char*)BBK_EDT_DISPLAY(size_text))
#define SELECTED_PATH ((unsigned char*)BBK_EDT_SELECT(path))
#define RECORDS ((NativeDownloadPointer volatile*)BBK_EDT_POINTERS)
#define ROM(p) ((unsigned char*)(unsigned)(p))
static int send(unsigned window,int message,unsigned wp,unsigned lp)
{return native_gui_SendMessage((int)window,message,wp,lp);}
static void copy(void *to,const volatile void *from,unsigned bytes)
{native_runtime_memcpy(ADDR(to),ADDR(from),bytes);}
static void format_metadata(volatile native_download_dictionary_record *record)
{
    copy((void*)&NUMBER,&record->word_count,4);
    native_runtime_sprintf((char*)NUMBER_TEXT,(const char*)BBK_DICT_TEXT_ROM(decimal),(int)NUMBER);
    copy((void*)&FILESIZE,&record->file_bytes,4);
    native_runtime_sprintf((char*)SIZE_TEXT,(const char*)BBK_DICT_TEXT_ROM(decimal),(int)FILESIZE);
    unsigned end=native_runtime_strlen(ADDR(SIZE_TEXT));
    copy(SIZE_TEXT+end,ROM(BBK_DICT_TEXT_ROM(unit)),6);
}
FN(native_download_dictionary_SwapLeadingBytes)
int native_download_dictionary_SwapLeadingBytes(unsigned char *data)
{
    unsigned first=*(const volatile unsigned char*)data;
    unsigned second=*(const volatile unsigned char*)(data+1);
    *(volatile unsigned short*)data=(unsigned short)((first<<8)|second);
    return 1;
}
FN(native_download_dictionary_SwapHalfwords)
int native_download_dictionary_SwapHalfwords(unsigned char *data)
{
    unsigned first=*(const volatile unsigned short*)data;
    unsigned second=*(const volatile unsigned short*)(data+2);
    *(volatile unsigned*)data=(first<<16)|second;
    return 1;
}
FN(native_download_dictionary_Initialize)
int native_download_dictionary_Initialize(void)
{
    native_runtime_memset(BBK_EDT_POINTERS,0,sizeof(native_download_records));COUNT=0;return 1;
}
FN(native_download_dictionary_Cleanup)
int native_download_dictionary_Cleanup(void)
{
    unsigned index=0;
    while(index<COUNT){
        volatile native_download_dictionary_record *record=RECORDS[index];
        if(record){
            native_runtime_free(ADDR(record));
            /* Stock loads r2 once at 02057f38 with index zero. The
             * back edge at 02057f66 targets 02057f3c and leaves that
             * callee-saved zero intact for every post-free store. */
            RECORDS[index]=0;
        }
        index=(unsigned char)(index+1u);
    }
    COUNT=0;return 1;
}
FN(native_download_dictionary_LoadList)
int native_download_dictionary_LoadList(int window,int list,unsigned raw_selection)
{
    unsigned selection=(unsigned char)raw_selection;
    unsigned char path[sizeof(native_download_selection.path)];
    struct NativeEdtFirstSector sector;
    struct ffblk found;
    unsigned word;
    copy(path,ROM(BBK_DICT_TEXT_ROM(directory)),BBK_EDT_DIRECTORY_BYTES+1);
    native_runtime_memset(ADDR(path+BBK_EDT_DIRECTORY_BYTES+1),0,
                          sizeof(path)-BBK_EDT_DIRECTORY_BYTES-1);
    int result=native_fs_findfirst((const char*)BBK_DICT_TEXT_ROM(wildcard),32,&found);
    send((unsigned)list,BBK_EDT_RESET,0,0);
    if(result==-1){
        COUNT=0;native_gui_UpdateWindow((unsigned)window,1);
        native_gui_MessageBox(0,(const signed char*)BBK_DICT_TEXT_ROM(empty_list),(const signed char*)BBK_DICT_TEXT_ROM(prompt_title),0x100000u);
        return 0;
    }
    if(result==0)for(;;){
        /* Only the first 260 bytes are refreshed per entry. Bytes beyond
         * that can retain the preceding long name after its terminator. */
        native_runtime_memset(ADDR(path+BBK_EDT_DIRECTORY_BYTES),0,
                              BBK_EDT_PATH_CLEAR_END-BBK_EDT_DIRECTORY_BYTES);
        unsigned length=native_runtime_strlen(ADDR(found.ff_name));
        copy(path+BBK_EDT_DIRECTORY_BYTES,found.ff_name,length);
        volatile native_download_dictionary_record *record=(void*)native_runtime_malloc(sizeof(native_download_dictionary_record));
        RECORDS[COUNT]=record;
        /* Factory has no allocation-failure check here. The original/old-C
         * OOM domain is stopped before this copy in validation, not executed.
         * Normal EDT metadata files and sufficient actual heap are required. */
        copy((void*)record,path,sizeof(record->filename));
        native_fs_read_cluster(0,(unsigned short)found.ff_StartLump,1,&sector);
        copy(&word,sector.count_bytes,sizeof(word));
        /* Bytes A B C D in storage become D C A B in RAM. */
        native_download_dictionary_SwapHalfwords((unsigned char*)&word);
        native_download_dictionary_SwapLeadingBytes((unsigned char*)&word);
        copy((void*)record->title,sector.title,sizeof(sector.title));
        send((unsigned)list,BBK_EDT_APPEND,0,ADDR(sector.title));
        copy((void*)&record->word_count,&word,sizeof(word));
        copy((void*)&record->file_bytes,&found.ff_fsize,sizeof(found.ff_fsize));
        COUNT=(unsigned char)(COUNT+1u);
        if(COUNT>=BBK_EDT_ROWS)break;
        if(native_fs_findnext(&found)!=0)break;
    }
    native_fs_findclose(&found);
    send((unsigned)list,BBK_EDT_SET_CURRENT,selection,0);
    native_gui_SetFocus((unsigned)list);
    return 1;
}
FN(native_download_dictionary_BuildMain)
void native_download_dictionary_BuildMain(volatile native_gui_main_create *info)
{
    info->style=0x28000000u;info->exstyle=0;info->caption=BBK_DICT_TEXT_ROM(download_action);
    info->menu=0;info->icon=0;info->host=0;
    info->callback=native_download_dictionary_Proc;
    info->left=0;info->top=0;info->right=(int)(DU32(BBK_SCREEN_WIDTH_ADDR)-1u);
    info->bottom=(int)(DU32(BBK_SCREEN_HEIGHT_ADDR)-21u);
    info->background=native_gui_GetSysPixelIndex(15);info->additional_data=0;
}
static int open_selected(int window)
{
    INDEX=(unsigned char)send(LIST,BBK_EDT_GET_ACTIVE,0,0);
    copy(SELECTED_PATH,RECORDS[INDEX],sizeof(native_download_selection.path));
    if(native_fs_access((const char*)SELECTED_PATH,0)==-1){
        native_download_dictionary_Cleanup();native_download_dictionary_Initialize();
        if(!(unsigned char)native_download_dictionary_LoadList(window,(int)LIST,0))
            send((unsigned)window,0x66,0,0);
        else{
            native_gui_MessageBox(window,(const signed char*)BBK_DICT_TEXT_ROM(missing),(const signed char*)BBK_DICT_TEXT_ROM(prompt_title),0x100000u);
            native_gui_UpdateWindow((unsigned)window,1);
        }
        return 0;
    }
    if(native_dictionary_OpenDownloaded((const char*)SELECTED_PATH,0)==0x7fe){
        send((unsigned)window,0x66,0,0);return 0;
    }
    native_gui_UpdateWindow((unsigned)window,1);return 1;
}
static void paint_metadata(int window)
{
    volatile DC *dc=native_gui_BeginPaint((unsigned)window);
    if(OWN_FONT){native_gui_DestroyLogFont(OWN_FONT);OWN_FONT=0;}
    OWN_FONT=native_gui_SetHdcFont((int)ADDR(dc),0);
    if(COUNT){
        native_gui_Rectangle((int)ADDR(dc),1,1,158,199);
        native_gui_TextOutLen((int)ADDR(dc),15,118,(const signed char*)BBK_DICT_TEXT_ROM(properties),-1);
        native_gui_Rectangle((int)ADDR(dc),1,115,158,133);
        for(unsigned char row=0;row<=7;row=(unsigned char)(row+1u)){
            int y=(int)row*2+117;
            native_gui_MoveTo((int)ADDR(dc),1,y);native_gui_LineTo((int)ADDR(dc),10,y);
            native_gui_MoveTo((int)ADDR(dc),70,y);native_gui_LineTo((int)ADDR(dc),158,y);
        }
        native_gui_TextOutLen((int)ADDR(dc),5,140,(const signed char*)BBK_DICT_TEXT_ROM(name_title),-1);
        native_gui_TextOutLen((int)ADDR(dc),5,158,(const signed char*)BBK_DICT_TEXT_ROM(count_title),-1);
        native_gui_TextOutLen((int)ADDR(dc),5,176,(const signed char*)BBK_DICT_TEXT_ROM(size_title),-1);
        const unsigned char *title=(const unsigned char*)RECORDS[INDEX]->title;
        if(native_runtime_strlen(ADDR(title))>8u){
            T_GUI_Extent extent;native_gui_GetTextExtent((int)ADDR(dc),(const signed char*)title,8,&extent);
            native_gui_TextOutLen((int)ADDR(dc),65,140,(const signed char*)title,8);
            native_gui_TextOutLen((int)ADDR(dc),extent.cx+68,140,(const signed char*)BBK_DICT_TEXT_ROM(ellipsis),-1);
        }else native_gui_TextOutLen((int)ADDR(dc),65,140,(const signed char*)title,14);
        native_gui_TextOutLen((int)ADDR(dc),65,158,(const signed char*)NUMBER_TEXT,14);
        native_gui_TextOutLen((int)ADDR(dc),65,176,(const signed char*)SIZE_TEXT,14);
    }
    native_gui_EndPaint((unsigned)window,dc);
}
FN(native_download_dictionary_Proc)
int native_download_dictionary_Proc(int window,int message,unsigned wp,unsigned lp)
{
    switch((unsigned)message){
    case 0x60:
        native_dictionary_SetContextText((const char*)BBK_DICT_TEXT_ROM(help_download));
        LIST=native_gui_CreateWindowEx(BBK_DICT_TEXT_ROM(list_class),BBK_DICT_TEXT_ROM(download_title),0x08008001u,0,BBK_EDT_LIST_ID,2,2,156,115,(unsigned)window,0);
        native_download_dictionary_LoadList(window,(int)LIST,0);
        if(!COUNT){send((unsigned)window,0x66,0,0);break;}
        native_runtime_memset(ADDR(NUMBER_TEXT),0,15);native_runtime_memset(ADDR(SIZE_TEXT),0,15);
        INDEX=0;format_metadata(RECORDS[0]);break;
    case 0x120:{
        unsigned notification=wp>>16;
        if((unsigned short)wp==BBK_EDT_LIST_ID && notification==1u){
            if(LOCKED==1u)break;
            INDEX=(unsigned char)send(LIST,BBK_EDT_GET_CURRENT,0,0);
            format_metadata(RECORDS[INDEX]);native_gui_UpdateWindow((unsigned)window,notification);
        }
        if(notification==7u)(void)open_selected(window);
        break;
    }
    case 0xb1:paint_metadata(window);break;
    case 0x10:
        if(wp==1u)native_gui_PostMessage(window,0x66,0,0);
        else if(wp==28u && open_selected(window))return 0;
        break;
    case 0x7fd:native_gui_Help(window,ROM(BBK_DICT_TEXT_ROM(help_download)));break;
    case 0x7fe:native_gui_PostMessage(window,0x66,0,0);break;
    case 0x66:
        native_gui_DestroyLogFont(OWN_FONT);OWN_FONT=0;
        native_gui_DestroyControl(LIST);native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
FN(native_download_dictionary)
int native_download_dictionary(int ignored_window)
{
    (void)ignored_window;native_message message;native_gui_main_create info;
    native_download_dictionary_Initialize();native_download_dictionary_BuildMain(&info);
    MAIN=native_gui_CreateMainWindow(&info);
    if(MAIN==0xffffffffu)return -1;
    while(native_gui_GetMessage(&message,0)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(MAIN);return native_download_dictionary_Cleanup();
}

/* Fixed storage. No startup clear is implied by the declarations. */
__attribute__((used,aligned(4),section(".bss.native_download_controls")))
volatile struct NativeDownloadControls native_download_controls;
_Static_assert(sizeof(native_download_controls)==8,"native_download_controls");
__attribute__((used,aligned(4),section(".bss.native_download_selection")))
volatile struct NativeDownloadSelection native_download_selection;
_Static_assert(sizeof(native_download_selection)==532,"native_download_selection");
__attribute__((used,aligned(1),section(".bss.native_download_locked")))
volatile unsigned char native_download_locked;
_Static_assert(sizeof(native_download_locked)==1,"native_download_locked");
__attribute__((used,aligned(4),section(".bss.native_download_menu_font")))
TextLogFont *volatile native_download_menu_font;
_Static_assert(sizeof(native_download_menu_font)==4,"native_download_menu_font");
__attribute__((used,aligned(4),section(".bss.native_download_records")))
NativeDownloadPointer volatile native_download_records[BBK_EDT_ROWS];
_Static_assert(sizeof(native_download_records)==400,"native_download_records");
__attribute__((used,aligned(4),section(".bss.native_download_window")))
volatile unsigned native_download_window;
_Static_assert(sizeof(native_download_window)==4,"native_download_window");
__attribute__((used,aligned(4),section(".bss.native_download_display")))
volatile struct NativeDownloadDisplay native_download_display;
_Static_assert(sizeof(native_download_display)==68,"native_download_display");
