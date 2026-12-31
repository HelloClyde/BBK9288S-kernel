/* SPDX-License-Identifier: Apache-2.0 */
/* The four ordinary providers of the complete five-target dispatcher.
 * Resource pointers are ordinary original data, with extent/relocation OPEN.
 * The modal text viewer has an explicitly typed cross-module interface. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_query_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_query_lookup.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_external_source.h"
#include "native_dictionary_services.h"
#include "native_dictionary_dialog.h"
unsigned native_dictionary_ConfigureSource(const char *,unsigned,unsigned);
const char *native_dictionary_SourceName(unsigned);
void native_dictionary_InitializeView(native_dictionary_lookup_view *);
#define VIEWER_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define W(a) (*(volatile unsigned *)(a))
#define H(a) (*(volatile unsigned short *)(a))
#define B(a) (*(volatile unsigned char *)(a))
#define MSG (*(volatile native_message *)BBK_DICT_CURRENT_EVENT)
#define PATH ((const char *)BBK_DICT_VIEW_ADDR(current_path))
#define TEXT_STATE ((volatile void *)BBK_DICT_PAGE(left))

VIEWER_FN(native_dictionary_RenderPrimary)
int native_dictionary_RenderPrimary(unsigned row)
{
    (void)native_runtime_memset(W(BBK_DICT_VIEW_ADDR(text_buffer)),0,BBK_DICT_TEXT_BYTES);
    if(B(BBK_DICT_VIEW_ADDR(kind))>9u){
        (void)native_dictionary_OpenExternalSource(PATH,1);
        (void)native_runtime_strcpy(BBK_DICT_VIEW_ADDR(external_path),(unsigned)PATH);
    }else B(BBK_DICT_VIEW_ADDR(language))=(unsigned char)native_dictionary_ClassifyPath(PATH,B(BBK_DICT_VIEW_ADDR(kind)));
    (void)native_dictionary_ReadPrimaryText(B(BBK_DICT_VIEW_ADDR(kind)),PATH,row,(unsigned char *)W(BBK_DICT_VIEW_ADDR(text_buffer)));
    int result;
    do{
        (void)native_dictionary_FormatViewerCaption(row,0);
        B(BBK_DICT_VIEW_ADDR(category))=0;
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_article));
        unsigned action=(unsigned char)native_dictionary_RunTextModal((int)W(BBK_DICT_NAV_ADDR(ui.window)),TEXT_STATE);
        result=(short)native_dictionary_ProcessTextActions(row,0,0,action,0);
    }while(result==0);
    return result;
}

VIEWER_FN(native_dictionary_RenderAlternative)
int native_dictionary_RenderAlternative(unsigned row)
{
    unsigned rows[375];
    (void)native_runtime_memset((unsigned)rows,0,1500);
    unsigned output=W(BBK_DICT_VIEW_ADDR(text_buffer));
    unsigned allocated=native_runtime_malloc(9000);
    if(!allocated)(void)native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(buffer_error));
    /* Original allocation failure continues, and count0 writes output[-1].
     * Neither unsafe original domain is silently repaired here. */
    (void)native_dictionary_ConfigureSource(PATH,B(BBK_DICT_VIEW_ADDR(kind)),9);
    unsigned count=(unsigned short)native_dictionary_CollectAlternativeRows(rows,row);
    unsigned first=rows[0];
    (void)native_dictionary_ConfigureSource(PATH,B(BBK_DICT_VIEW_ADDR(kind)),10);
    (void)native_dictionary_ReadText((int)first,(unsigned char *)allocated,9000,(short)count);
    unsigned input=allocated;
    for(unsigned n=0;n<count;++n){
        while(B(input)!=13u){B(output)=B(input);++output;++input;}
        ++input;B(output++)=13;
        unsigned length=native_runtime_strlen(input);
        (void)native_runtime_memcpy(output,input,length);output+=length;
        input+=length+1u;B(output++)=13;
    }
    native_runtime_free(allocated);B(--output)=0;H(BBK_DICT_PAGE(first_line))=0;
    int result;
    do{
        (void)native_dictionary_FormatViewerCaption(first,1);
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_properties));
        H(BBK_DICT_PAGE(height))=(unsigned short)(H(BBK_SCREEN_HEIGHT_ADDR)-H(BBK_DICT_PAGE(top)));
        unsigned action=(unsigned char)native_dictionary_RunTextModal((int)W(BBK_DICT_NAV_ADDR(ui.window)),TEXT_STATE);
        result=(short)native_dictionary_ProcessTextActions(row,0,0,action,1);
    }while(result!=1);
    return result;
}

VIEWER_FN(native_dictionary_RenderVariant)
int native_dictionary_RenderVariant(unsigned row,unsigned raw_variant,unsigned raw_prefix)
{
    unsigned variant=(unsigned char)raw_variant;
    unsigned source=W(BBK_DICT_PAGE(selected)),b1=B(source+1u);
    unsigned packed=(unsigned)B(source+3u)&((b1<<1)|0x7fu);
    packed|=((unsigned)B(source+2u)&(b1|0x7fu))<<8;
    packed|=((b1>>3)&7u)<<16;
    unsigned output=W(BBK_DICT_VIEW_ADDR(text_buffer));
    if((unsigned char)raw_prefix){
        unsigned cursor=source-1u;
        (void)native_runtime_strcpy(output,BBK_DICT_ERRORS_ROM(meaning));
        output+=4;
        while(cursor>W(BBK_DICT_VIEW_ADDR(text_buffer))){
            if(B(cursor)==13u&&((B(cursor+1u)==32u&&(unsigned char)(B(cursor+2u)-49u)<=8u)||B(cursor+1u)==45u)){
                if(B(cursor+1u)!=45u)B(output++)=B(cursor+2u);
                unsigned digit=B(cursor+3u);
                if(digit-48u<=9u)B(output++)=(unsigned char)digit;
                break;
            }
            --cursor;
        }
        B(output++)=13;
    }
    (void)native_dictionary_ConfigureSource(PATH,B(BBK_DICT_VIEW_ADDR(kind)),variant);
    (void)native_dictionary_ReadText((int)packed,(unsigned char *)output,0x5000,1);
    unsigned result;
    do{
        (void)native_dictionary_FormatViewerCaption(row,B(BBK_DICT_VIEW_ADDR(category)));
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_properties));
        unsigned action=(unsigned char)native_dictionary_RunTextModal((int)W(BBK_DICT_NAV_ADDR(ui.window)),TEXT_STATE);
        result=(unsigned short)native_dictionary_ProcessTextActions(row,0,0,action,1);
    }while(result!=1u);
    return (int)result;
}

/* 02049724 reads its caller's saved R2. Pass the live count from 0204959a explicitly. */
/* External callers of the original entry carry a live value in R2.
 * Transfer it as an ordinary final parameter before using the stack.
 * Recovered callers already pass this value directly to WithState. */
/* No CALL or stack adjustment. Both linker scripts require the body
 * to begin immediately after the final register move. */
__attribute__((used,naked,section(".c_native_dictionary_ProcessRelatedSelection")))
int native_dictionary_ProcessRelatedSelection(unsigned *rows,int raw_index,int raw_count)
{
    __asm__ volatile("ld.w %r9, %r2\n");
}

__attribute__((used,noinline,section(".c_body_native_dictionary_ProcessRelatedSelection")))
int native_dictionary_ProcessRelatedSelectionWithState(unsigned *rows,int raw_index,int raw_count,unsigned saved_line)
{
    int index=(short)raw_index,count=(short)raw_count;
    (void)native_dictionary_InitializeViewerState();B(BBK_DICT_VIEW_ADDR(category))=0;
    for(;;){
        if(index<0){
            H(BBK_DICT_PAGE(first_line))=(unsigned short)saved_line;unsigned snapshot=W(BBK_DICT_TEXT_RAM(snapshot));index=0;
            if(snapshot)native_dictionary_RestoreSnapshot(snapshot);
            (void)native_dictionary_ShowMessage((const char *)BBK_DICT_CONFIG_ROM(first_message));
        }
        if(index>=count){
            H(BBK_DICT_PAGE(first_line))=(unsigned short)saved_line;unsigned snapshot=W(BBK_DICT_TEXT_RAM(snapshot));
            index=(short)((unsigned)count-1u);
            if(snapshot)native_dictionary_RestoreSnapshot(snapshot);
            (void)native_dictionary_ShowMessage((const char *)BBK_DICT_CONFIG_ROM(last_message));
        }
        unsigned snapshot=W(BBK_DICT_TEXT_RAM(snapshot));
        if(snapshot){native_runtime_free(snapshot);W(BBK_DICT_TEXT_RAM(snapshot))=0;}
        unsigned item=(unsigned)rows+4u*(unsigned)index;
        (void)native_dictionary_FormatViewerCaption(W(item),0);
        (void)native_dictionary_ReadPrimaryText(B(BBK_DICT_VIEW_ADDR(kind)),(const char *)BBK_DICT_VIEW_ADDR(current_path),W(item),(unsigned char *)W(BBK_DICT_VIEW_ADDR(text_buffer)));
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_article));
        unsigned action=(unsigned char)native_dictionary_RunTextModal((int)W(BBK_DICT_NAV_ADDR(ui.window)),(volatile void *)BBK_DICT_PAGE(left));
        unsigned row=W(item);W(BBK_DICT_ROWS_ADDR(row))=row;W(BBK_DICT_ROWS_ADDR(related_row))=row;B(BBK_DICT_VIEW_ADDR(previous_kind))=B(BBK_DICT_VIEW_ADDR(kind));
        if((short)native_dictionary_ProcessTextActions(W(item),0,1,action,0)!=1)continue;
        (void)native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,W(BBK_DICT_NAV_ADDR(ui.window)));
        unsigned key=MSG.lp;
        if(key==0x69u||key==0x6au){
            int next=(short)((unsigned)index+(key==0x69u?~0u:1u));
            saved_line=H(BBK_DICT_PAGE(first_line));index=next;
            (void)native_dictionary_InitializeViewerState();continue;
        }
        if(MSG.message==0x806)return 0;
        if(MSG.message==0x7fc){MSG.message=0x801;MSG.lp=MSG.wp;MSG.wp=0x803;W(BBK_DICT_ROWS_ADDR(row))=W((unsigned)rows+4u*(unsigned)index);}
        if(MSG.message==1&&B(BBK_DICT_PAGE(family))==3u){MSG.message=0x801;MSG.lp=MSG.wp;MSG.wp=0x807;W(BBK_DICT_ROWS_ADDR(row))=W((unsigned)rows+4u*(unsigned)index);}
        if(MSG.message==0x10&&B(BBK_DICT_PAGE(family))==3u){MSG.message=0x801;MSG.lp=MSG.wp;MSG.wp=0x808;W(BBK_DICT_ROWS_ADDR(row))=W((unsigned)rows+4u*(unsigned)index);}
        H(BBK_DICT_PAGE(first_line))=0;W(BBK_DICT_PAGE(selected_bytes))=0;
        (void)native_gui_PostMessage((int)W(BBK_DICT_NAV_ADDR(ui.window)),MSG.message,MSG.wp,MSG.lp);return 1;
    }
}

VIEWER_FN(native_dictionary_RunRelatedList)
int native_dictionary_RunRelatedList(unsigned row,unsigned raw_subsource,unsigned raw_restore_subsource)
{
    char caption[20];unsigned rows[375];
    (void)native_runtime_memset((unsigned)caption,0,20);
    (void)native_runtime_memset((unsigned)rows,0,1500);
    (void)native_dictionary_ConfigureSource(PATH,B(BBK_DICT_VIEW_ADDR(kind)),(unsigned char)raw_subsource);
    int raw_count=native_dictionary_CollectRelatedRows(rows,row);
    unsigned count=(unsigned short)raw_count,category=B(BBK_DICT_VIEW_ADDR(category));
    if(!count)return raw_count;
    native_dictionary_lookup_view *view=(native_dictionary_lookup_view *)BBK_DICT_RELATED_LIST;
    (void)native_runtime_memset((unsigned)view,0,44);
    native_dictionary_InitializeView(view);view->flags32[3]=0;
    for(;;){
        B(BBK_DICT_VIEW_ADDR(category))=(unsigned char)category;
        (void)native_dictionary_ConfigureSource(PATH,B(BBK_DICT_VIEW_ADDR(kind)),(unsigned char)raw_restore_subsource);
        view->rows=rows;view->row_count=(unsigned short)count;
        (void)native_runtime_strcpy((unsigned)caption,(unsigned)native_dictionary_SourceName(B(BBK_DICT_VIEW_ADDR(kind))));
        (void)native_runtime_strcat((unsigned)caption,W(BBK_DICT_CATALOG_ADDR(captions)+4u*B(BBK_DICT_VIEW_ADDR(category))));
        view->caption=caption;
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_property_list));
        int selection=native_dictionary_RunLookupView(view);
        /* Original CALL.D GetMessage stores PRE-call R4 selection. */
        (void)native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,W(BBK_DICT_NAV_ADDR(ui.window)));
        if(MSG.message==0x7fe)return native_gui_PostMessage((int)W(BBK_DICT_NAV_ADDR(ui.window)),MSG.message,MSG.wp,MSG.lp);
        if(MSG.message==0x10&&MSG.wp==1u){
            MSG.message=0x800;W(BBK_DICT_ROWS_ADDR(row))=row;
            return native_gui_PostMessage((int)W(BBK_DICT_NAV_ADDR(ui.window)),MSG.message,MSG.wp,MSG.lp);
        }
        if(MSG.message==0x7fc)continue;
        /* Original959A retains its U16 count in callee-saved R2, which the
         * original9724 reads as its initial saved-line state on clamp paths.
         * Carry that producer explicitly; do not invent a zero seed. */
        int result=(short)native_dictionary_ProcessRelatedSelectionWithState(rows,(short)selection,(short)count,count);
        if(result)return result;
    }
}
