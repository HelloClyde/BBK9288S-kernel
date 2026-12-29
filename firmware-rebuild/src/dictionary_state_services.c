/* Original dictionary state/resource services; original quirks preserved. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_file_header_ram.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_decoder_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_source_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_services.h"
#include "native_gui_fillbox.h"
#include "native_dictionary_search_rows.h"
void native_dictionary_ReadConfig(int);
void native_dictionary_ResetViewState(void);
void native_dictionary_ReleaseViewBuffer(void);
void native_dictionary_CloseConfig(void);
int native_dictionary_ErrorMessage(const char *);
void native_dictionary_FillBackground(int,int,int,int,int,unsigned);

DICT_FN(native_dictionary_ResetViewState)
void native_dictionary_ResetViewState(void)
{
    DICT_LOOKUP.cached_data=0;DICT_SOURCE_RAM.index_read=0;
    DICT_INPUT.index_offset=0;DICT_SOURCE_RAM.file=0;
    DICT_LOOKUP.field_90=0;DICT_LOOKUP.field_8c=0;
}

DICT_FN(native_dictionary_ReleaseViewBuffer)
void native_dictionary_ReleaseViewBuffer(void)
{if(DICT_LOOKUP.cached_data){native_runtime_free(DICT_LOOKUP.cached_data);DICT_LOOKUP.cached_data=0;}}

DICT_FN(native_dictionary_ErrorMessage)
int native_dictionary_ErrorMessage(const char *text)
{return native_gui_MessageBox(0,(const signed char *)text,(const signed char *)BBK_DICT_CONFIG_ROM(hint_title),0);}

DICT_FN(native_dictionary_FillBackground)
void native_dictionary_FillBackground(int dc,int x,int y,int width,int height,unsigned color)
{(void)native_gui_SetBrushColor((unsigned)dc,color);native_gui_FillBox(dc,x,y,width,height);}

DICT_FN(native_dictionary_ReadConfig)
void native_dictionary_ReadConfig(int window)
{
    DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file))=(unsigned)native_fs_fopen((const char *)BBK_DICT_ERRORS_ROM(voice_index_path),(const char *)BBK_DICT_ERRORS_ROM(read_mode));
    if(!DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file))){
        if(DICT_BYTE(BBK_DICT_MENU_ADDR(opening_config))&&DICT_DC)
            native_dictionary_FillBackground((int)DICT_DC,0,0,(int)DICT_WORD(BBK_SCREEN_WIDTH_ADDR),(int)DICT_WORD(BBK_SCREEN_HEIGHT_ADDR),native_gui_GetSysPixelIndex(15));
        (void)native_gui_MessageBox(window,(const signed char *)BBK_DICT_ERRORS_ROM(index_missing),(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000u);
    }else{
        (void)native_fs_fread((void *)BBK_DICT_VOICE_INDEX(0),1,sizeof(native_dictionary_voice_index),(struct u_FAT_FILE *)DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file)));
        unsigned saved=DICT_WORD(BBK_DICT_VOICE_INDEX(2));
        DICT_WORD(BBK_DICT_VOICE_INDEX(2))=DICT_WORD(BBK_DICT_VOICE_INDEX(3));DICT_WORD(BBK_DICT_VOICE_INDEX(3))=saved;
    }
}

DICT_FN(native_dictionary_CloseConfig)
void native_dictionary_CloseConfig(void)
{if(DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file))){(void)native_fs_fclose((struct u_FAT_FILE *)DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file)));DICT_WORD(BBK_DICT_NAV_ADDR(ui.config_file))=0;}}

DICT_FN(native_dictionary_Reset)
void native_dictionary_Reset(void)
{
    DICT_BYTE(BBK_DICT_VIEW_ADDR(field_739a))=0;DICT_WORD(BBK_DICT_ROWS_ADDR(search_row_count))=0;
    DICT_WORD(BBK_DICT_VIEW_SOURCE(external_paths))=0;DICT_BYTE(BBK_DICT_ROWS_ADDR(buffered))=0;DICT_BYTE(BBK_DICT_ROWS_ADDR(open_result))=8;
    (void)native_runtime_memset(BBK_DICT_VIEW_ADDR(current_path),0,BBK_DICT_PATH_BYTES);
    (void)native_runtime_memset(BBK_DICT_VIEW_ADDR(collection_path),0,BBK_DICT_PATH_BYTES);
    (void)native_runtime_memset(BBK_DICT_VIEW_ADDR(external_path),0,BBK_DICT_PATH_BYTES);
    (void)native_runtime_memset(BBK_DICT_VIEW_ADDR(current_path),0,BBK_DICT_PATH_BYTES);
    DICT_WORD(BBK_DICT_VIEW_ADDR(text_buffer))=native_runtime_malloc(BBK_DICT_TEXT_BYTES);
    if(!DICT_WORD(BBK_DICT_VIEW_ADDR(text_buffer)))(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(data_error));
    else (void)native_runtime_memset(DICT_WORD(BBK_DICT_VIEW_ADDR(text_buffer)),0,BBK_DICT_TEXT_BYTES);
    DICT_WORD(BBK_DICT_VIEW_ADDR(query_buffer))=native_runtime_malloc(BBK_DICT_QUERY_BYTES);
    if(!DICT_WORD(BBK_DICT_VIEW_ADDR(query_buffer)))(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(list_error));
    else (void)native_runtime_memset(DICT_WORD(BBK_DICT_VIEW_ADDR(query_buffer)),0,BBK_DICT_QUERY_BYTES);
    DICT_BYTE(BBK_DICT_MENU_ADDR(opening_config))=1;native_dictionary_ReadConfig((int)DICT_WINDOW);DICT_BYTE(BBK_DICT_MENU_ADDR(opening_config))=0;
    native_dictionary_ResetViewState();DICT_WORD(BBK_DICT_NAV_ADDR(search_enabled))=1;
}

DICT_FN(native_dictionary_ReleaseBuffers)
int native_dictionary_ReleaseBuffers(void)
{
    native_runtime_free(DICT_CONFIG_RAM.table_a);native_runtime_free(DICT_CONFIG_RAM.table_b);
    DICT_CONFIG_RAM.table_a=0;DICT_CONFIG_RAM.table_b=0;
    if(DICT_CONFIG_RAM.file){
        (void)native_fs_fclose((struct u_FAT_FILE *)DICT_CONFIG_RAM.file);DICT_CONFIG_RAM.file=0;
        (void)native_runtime_memset((unsigned)DICT_CONFIG_RAM.name,0,sizeof(DICT_CONFIG_RAM.name));
    }
    (void)native_runtime_memset(BBK_DICT_HEADER_AT(first),0,sizeof(native_dictionary_headers.first));(void)native_runtime_memset(BBK_DICT_HEADER_AT(index),0,BBK_DICT_HEADER_BYTES);
    return 1;
}

DICT_FN(native_dictionary_ReleaseView)
void native_dictionary_ReleaseView(void)
{
    if(DICT_SOURCE_RAM.file){
        (void)native_fs_fclose((struct u_FAT_FILE *)DICT_SOURCE_RAM.file);DICT_SOURCE_RAM.file=0;
        (void)native_runtime_memset((unsigned)DICT_SOURCE_RAM.name,0,sizeof(DICT_SOURCE_RAM.name));
    }
    native_dictionary_ReleaseViewBuffer();
}

DICT_FN(native_dictionary_Cleanup)
void native_dictionary_Cleanup(int mode)
{
    native_runtime_free(DICT_WORD(BBK_DICT_VIEW_ADDR(text_buffer)));DICT_WORD(BBK_DICT_VIEW_ADDR(text_buffer))=0;
    native_runtime_free(DICT_WORD(BBK_DICT_VIEW_ADDR(query_buffer)));DICT_WORD(BBK_DICT_VIEW_ADDR(query_buffer))=0;
    if(DICT_WORD(BBK_DICT_VIEW_SOURCE(external_paths)))native_runtime_free(DICT_WORD(BBK_DICT_VIEW_SOURCE(external_paths)));
    /* Original leaves22E951C dangling after free; do not conceal this quirk. */
    if(mode!=2){
        native_gui_ReleaseDC((volatile struct native_gui_device_context *)DICT_DC);
        (void)native_gui_DestroyMainWindow(DICT_WINDOW);native_gui_MainWindowCleanup(DICT_WINDOW);
    }
    if(DICT_WORD(BBK_DICT_TEXT_RAM(main_font))){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_WORD(BBK_DICT_TEXT_RAM(main_font)));DICT_WORD(BBK_DICT_TEXT_RAM(main_font))=0;}
    if(DICT_FONT){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_FONT);DICT_FONT=0;}
    native_dictionary_CloseConfig();
}

DICT_FN(native_dictionary_SearchInitialize)
int native_dictionary_SearchInitialize(void)
{
    if(!DICT_WORD(BBK_DICT_NAV_ADDR(search_enabled))||DICT_WORD(BBK_DICT_ROWS_ADDR(search_row_count))||DICT_WORD(BBK_DICT_VIEW_SOURCE(external_paths)))return 1;
    unsigned pointer=native_runtime_malloc(0x5a00u);DICT_WORD(BBK_DICT_VIEW_SOURCE(external_paths))=pointer;
    if(!pointer){(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(names_error));DICT_WORD(BBK_DICT_ROWS_ADDR(search_row_count))=0;return -1;}
    (void)native_runtime_memset(pointer,0,0x5a00u);native_dictionary_InitializeSearchRows((void *)pointer);return 1;
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_view_ram")))
__typeof__(native_dictionary_view_ram) native_dictionary_view_ram;
_Static_assert(sizeof(native_dictionary_view_ram)==1580,"native_dictionary_view_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_line_ram")))
__typeof__(native_dictionary_line_ram) native_dictionary_line_ram;
_Static_assert(sizeof(native_dictionary_line_ram)==120,"native_dictionary_line_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_rows_ram")))
__typeof__(native_dictionary_rows_ram) native_dictionary_rows_ram;
_Static_assert(sizeof(native_dictionary_rows_ram)==28,"native_dictionary_rows_ram extent");
