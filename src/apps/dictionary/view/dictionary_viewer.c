/* SPDX-License-Identifier: Apache-2.0 */
/* Complete original RunDetail304 and five-target Dispatch160 policies. */
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_viewer.h"
#define VIEW_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define VW(a) (*(volatile unsigned *)(a))
#define VH(a) (*(volatile unsigned short *)(a))
#define VB(a) (*(volatile unsigned char *)(a))
#define VMSG (*(volatile native_message *)BBK_DICT_CURRENT_EVENT)
#define VRECORD ((volatile native_dictionary_viewer_record *)BBK_DICT_RECORD_SLOT(0))
#define VPATH ((const char *)BBK_DICT_VIEW_ADDR(current_path))
static const char viewer_top_message[]="\xd2\xd1\xb5\xbd\xd7\xca\xc1\xcf\xb6\xa5\xb6\xcb\xa3\xa1";
static const char viewer_bottom_message[]="\xd2\xd1\xb5\xbd\xd7\xca\xc1\xcf\xc4\xa9\xb6\xcb\xa3\xa1";
static __attribute__((always_inline)) inline void post_current(void)
{
    int window=(int)VW(BBK_DICT_NAV_ADDR(ui.window));
    int message=VMSG.message;unsigned wp=VMSG.wp,lp=VMSG.lp;
    (void)native_gui_PostMessage(window,message,wp,lp);
}
static __attribute__((always_inline)) inline void capture_entry(native_dictionary_viewer_frame *f,unsigned row)
{
    VB(BBK_DICT_NAV_ADDR(level))=1;
    (void)native_dictionary_CaptureViewerRecord(VRECORD,f->entry_path,row,VB(BBK_DICT_VIEW_SOURCE(entry_kind)));
}
static __attribute__((always_inline)) inline void reset_after_capture(unsigned count)
{
    VH(BBK_DICT_NAV_ADDR(saved[0].line))=0;VW(BBK_DICT_NAV_ADDR(saved[0].cursor544))=1;VW(BBK_DICT_NAV_ADDR(saved[0].count536))=count;
    (void)native_dictionary_InitializeViewerState();
}
static __attribute__((always_inline)) inline void release_snapshot(void)
{
    unsigned snapshot=VW(BBK_DICT_TEXT_RAM(snapshot));
    if(snapshot){native_runtime_free(snapshot);VW(BBK_DICT_TEXT_RAM(snapshot))=0;}
}
VIEW_FN(native_dictionary_RunDetail)
int native_dictionary_RunDetail(unsigned entry_row,int raw_mode)
{
    native_dictionary_viewer_frame f;
    f.mode=(short)raw_mode;
    unsigned entry_count=VW(BBK_DICT_ROWS_ADDR(entry_count));
    f.saved_line=0;VW(BBK_DICT_ROWS_ADDR(row))=entry_row;VB(BBK_DICT_NAV_ADDR(level))=0;
    VH(BBK_DICT_VIEWER_MODE)=(unsigned short)f.mode;
    VMSG.message=0x802;VMSG.wp=0x800;
    VB(BBK_DICT_VIEW_SOURCE(entry_kind))=VB(BBK_DICT_VIEW_ADDR(kind));
    (void)native_runtime_strcpy((unsigned)f.entry_path,BBK_DICT_VIEW_ADDR(current_path));
    (void)native_gui_EmptyMessages((int)VW(BBK_DICT_NAV_ADDR(ui.window)));
    post_current();(void)native_dictionary_InitializeViewerState();
    while(native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,VW(BBK_DICT_NAV_ADDR(ui.window)))!=0){
        int event=VMSG.message;
        if(event==0x801){VMSG.message=(int)VMSG.wp;VMSG.wp=VMSG.lp;event=VMSG.message;}
        switch(event){
        case 0x12:{
            unsigned key=VMSG.wp;
            if(key==0x69u){
                unsigned old=VW(BBK_DICT_ROWS_ADDR(row));VW(BBK_DICT_ROWS_ADDR(row))=old-1u;
                /* Original SUB -> JRGE observes signed overflow as well as
                 * sign. INT_MIN must clamp, not accept its wrapped result. */
                if((int)old>=1){capture_entry(&f,entry_row);reset_after_capture(entry_count);}
                else{
                    VW(BBK_DICT_ROWS_ADDR(row))=0;unsigned snapshot=VW(BBK_DICT_TEXT_RAM(snapshot));
                    if(snapshot)native_dictionary_RestoreSnapshot(snapshot);
                    (void)native_dictionary_ShowMessage(viewer_top_message);
                }
                release_snapshot();
                (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);
            }else if(key==0x6au){
                unsigned next=VW(BBK_DICT_ROWS_ADDR(row))+1u;VW(BBK_DICT_ROWS_ADDR(row))=next;
                unsigned count=VW(BBK_DICT_ROWS_ADDR(entry_count));
                if((int)next<(int)count){capture_entry(&f,entry_row);reset_after_capture(entry_count);}
                else{
                    VW(BBK_DICT_ROWS_ADDR(row))=count-1u;unsigned snapshot=VW(BBK_DICT_TEXT_RAM(snapshot));
                    if(snapshot)native_dictionary_RestoreSnapshot(snapshot);
                    (void)native_dictionary_ShowMessage(viewer_bottom_message);
                }
                release_snapshot();
                (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);
            }else if(key==28u){
                unsigned cursor=1;
                if(VB(BBK_DICT_NAV_ADDR(level))==0){f.saved_line=VH(BBK_DICT_PAGE(first_line));cursor=VW(BBK_DICT_PAGE(cursor));}
                capture_entry(&f,entry_row);VH(BBK_DICT_NAV_ADDR(saved[0].line))=(unsigned short)f.saved_line;
                VW(BBK_DICT_NAV_ADDR(saved[0].cursor544))=cursor;
                unsigned count=native_dictionary_SourceCount(VB(BBK_DICT_VIEW_ADDR(kind)));
                VW(BBK_DICT_ROWS_ADDR(entry_count))=count;VW(BBK_DICT_NAV_ADDR(saved[0].count536))=entry_count;
                (void)native_dictionary_InitializeViewerState();
                (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);
            }
            break;}
        case 2:{
            unsigned cursor=1;
            if(VB(BBK_DICT_NAV_ADDR(level))==0){f.saved_line=VH(BBK_DICT_PAGE(first_line));cursor=VW(BBK_DICT_PAGE(cursor));}
            capture_entry(&f,entry_row);VH(BBK_DICT_NAV_ADDR(saved[0].line))=(unsigned short)f.saved_line;
            VW(BBK_DICT_NAV_ADDR(saved[0].cursor544))=cursor;
            unsigned count=native_dictionary_SourceCount(VB(BBK_DICT_VIEW_ADDR(kind)));
            VW(BBK_DICT_ROWS_ADDR(entry_count))=count;VW(BBK_DICT_NAV_ADDR(saved[0].count536))=entry_count;
            (void)native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),BBK_DICT_VIEW_ADDR(collection_path));
            (void)native_dictionary_InitializeViewerState();
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);
            break;}
        case 0x7fc:
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);
            if(VB(BBK_DICT_MENU_ADDR(related))==1u)VB(BBK_DICT_MENU_ADDR(related))=0;
            else capture_entry(&f,entry_row);
            break;
        case 0x803:
            capture_entry(&f,entry_row);reset_after_capture(entry_count);
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x7fc);break;
        case 0x807:
            capture_entry(&f,entry_row);reset_after_capture(entry_count);
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),1);break;
        case 0x808:
            capture_entry(&f,entry_row);reset_after_capture(entry_count);
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),16);break;
        case 0x802:
            (void)native_dictionary_DispatchViewer(VW(BBK_DICT_ROWS_ADDR(row)),0x800);break;
        case 0x7fe:return 0x7fe;
        case 0x804:
            if(f.mode>1)break;
            if(VB(BBK_DICT_NAV_ADDR(level))!=0){
                (void)native_runtime_memcpy((unsigned)&f.record,BBK_DICT_RECORD_SLOT(0),sizeof f.record);
                (void)native_dictionary_RestoreViewerRecord(&f.record);
            }
            return 0x804;
        case 0x11:return 0x806;
        case 0x806:
            if(f.mode>0 || VB(BBK_DICT_NAV_ADDR(level))==0)return 0x806;
            {unsigned char level=(unsigned char)(VB(BBK_DICT_NAV_ADDR(level))-1u);VB(BBK_DICT_NAV_ADDR(level))=level;
             (void)native_runtime_memcpy((unsigned)&f.record,BBK_DICT_RECORD_SLOT(level),sizeof f.record);
             (void)native_dictionary_RestoreViewerRecord(&f.record);}
            if(VB(BBK_DICT_NAV_ADDR(level))==0)VB(BBK_DICT_VIEW_ADDR(language))=VB(BBK_DICT_VIEW_ADDR(selected_source));
            VMSG.message=0x802;VMSG.wp=0x800;post_current();break;
        default:break;
        }
    }
    return 1;
}

VIEW_FN(native_dictionary_DispatchViewer)
int native_dictionary_DispatchViewer(unsigned row,int raw_event)
{
    int event=(short)raw_event;
    unsigned short saved_line=VH(BBK_DICT_PAGE(first_line));
    unsigned saved_format=VW(BBK_DICT_PAGE(selected_bytes)),saved_text=VW(BBK_DICT_PAGE(selected));
    VMSG.message=event;VW(BBK_DICT_ROWS_ADDR(row))=row;post_current();
    while(native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,VW(BBK_DICT_NAV_ADDR(ui.window)))!=0){
        event=VMSG.message;
        switch(event){
        case 1:case 16:{
            unsigned key=VMSG.wp;
            if(key==0x31u){VH(BBK_DICT_PAGE(first_line))=0;VB(BBK_DICT_VIEW_ADDR(category))=2;(void)native_dictionary_RenderVariant(VW(BBK_DICT_ROWS_ADDR(row)),3,1);}
            else if(key==0x36u){VH(BBK_DICT_PAGE(first_line))=0;VB(BBK_DICT_VIEW_ADDR(category))=5;(void)native_dictionary_RenderVariant(VW(BBK_DICT_ROWS_ADDR(row)),4,0);}
            else if(key==0x37u){VH(BBK_DICT_PAGE(first_line))=0;VB(BBK_DICT_VIEW_ADDR(category))=6;(void)native_dictionary_RenderVariant(VW(BBK_DICT_ROWS_ADDR(row)),8,0);}
            break;}
        case 0x7fc:{
            unsigned choice=(unsigned)VB(BBK_DICT_MENU_ADDR(action))-1u;
            if(choice>4u)break;
            /* Exact original five bounded ROM targets; ordinary C switch,
             * never a copied original-code-pointer table. */
            switch(choice){
            case 0:(void)native_dictionary_RunRelatedList(VW(BBK_DICT_ROWS_ADDR(row)),12,0);break;
            case 1:{unsigned short line=VH(BBK_DICT_PAGE(first_line));(void)native_dictionary_RenderAlternative(VW(BBK_DICT_ROWS_ADDR(row)));VH(BBK_DICT_PAGE(first_line))=line;break;}
            case 2:(void)native_dictionary_RunRelatedList(VW(BBK_DICT_ROWS_ADDR(row)),5,0);break;
            case 3:(void)native_dictionary_RunRelatedList(VW(BBK_DICT_ROWS_ADDR(row)),6,0);break;
            case 4:(void)native_dictionary_RunRelatedList(VW(BBK_DICT_ROWS_ADDR(row)),7,0);break;
            }
            break;}
        case 0x800:
            VW(BBK_DICT_PAGE(selected))=saved_text;VH(BBK_DICT_PAGE(first_line))=saved_line;VW(BBK_DICT_PAGE(selected_bytes))=saved_format;
            (void)native_dictionary_RenderPrimary(row);
            saved_line=VH(BBK_DICT_PAGE(first_line));saved_format=VW(BBK_DICT_PAGE(selected_bytes));saved_text=VW(BBK_DICT_PAGE(selected));
            break;
        case 0x801:post_current();return 1;
        case 0x11:case 0x806:case 0x803:case 0x807:case 0x808:post_current();return 0x806;
        case 0x7fe:post_current();return 0x7fe;
        default:break;
        }
    }
    return 1;
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_saved_records")))
__typeof__(native_dictionary_saved_records) native_dictionary_saved_records;
_Static_assert(sizeof(native_dictionary_saved_records)==1096,"native_dictionary_saved_records extent");

__attribute__((used,aligned(1),section(".bss.native_dictionary_saved_level")))
__typeof__(native_dictionary_saved_level) native_dictionary_saved_level;
_Static_assert(sizeof(native_dictionary_saved_level)==1,"native_dictionary_saved_level extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_windows")))
__typeof__(native_dictionary_windows) native_dictionary_windows;
_Static_assert(sizeof(native_dictionary_windows)==12,"native_dictionary_windows extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_search_enabled")))
__typeof__(native_dictionary_search_enabled) native_dictionary_search_enabled;
_Static_assert(sizeof(native_dictionary_search_enabled)==4,"native_dictionary_search_enabled extent");

__attribute__((used,aligned(1),section(".bss.native_dictionary_field_7b38")))
__typeof__(native_dictionary_field_7b38) native_dictionary_field_7b38;
_Static_assert(sizeof(native_dictionary_field_7b38)==1,"native_dictionary_field_7b38 extent");
