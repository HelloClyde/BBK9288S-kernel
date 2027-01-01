/* SPDX-License-Identifier: Apache-2.0
 * Original key policy, population, row-output wrapper and byte conversion.
 * The list consumes a single row and ignores the text length result.
 */
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_key_list.h"
#include "native_dictionary_query_text.h"
#define LIST_CHILD DICT_WORD(BBK_DICT_LIST(child))
#define LIST_PAGE DICT_WORD(BBK_DICT_DIALOG_RAM(rows_per_page))
static __attribute__((always_inline)) inline native_dictionary_lookup_view *list_view(void)
{return(native_dictionary_lookup_view*)DICT_WORD(BBK_DICT_LIST(lookup_view));}
static __attribute__((always_inline)) inline int sum32(int a,int b)
{return(int)((unsigned)a+(unsigned)b);}
static __attribute__((always_inline)) inline int difference32(int a,int b)
{return(int)((unsigned)a-(unsigned)b);}
static __attribute__((always_inline)) inline int selection(unsigned lp)
{return native_gui_SendMessage((int)LIST_CHILD,0xf19f,0,lp);}

DICT_FN(native_dictionary_HandleListKey)
void native_dictionary_HandleListKey(unsigned window,unsigned wp,unsigned lp)
{
    unsigned key=(unsigned short)wp;
    if(key==1u || key==28u){
        if(key==28u)DICT_BYTE(BBK_DICT_DIALOG_RAM(force))=1;
        DICT_WORD(BBK_DICT_MODAL(message))=0x10;
        DICT_WORD(BBK_DICT_MODAL(wp))=wp;
        DICT_WORD(BBK_DICT_MODAL(lp))=lp;
        int selected=selection(0);
        list_view()->scroll=selected;
        (void)native_gui_PostMessage((int)window,0x66,0,0);
        return;
    }
    if(key==105u || key==106u){
        (void)native_gui_SendMessage((int)LIST_CHILD,0x10,wp,lp);
        return;
    }
    if(key==108u){
        int next=sum32(selection(0),1);
        native_dictionary_lookup_view *view=list_view();
        int absolute=sum32(sum32(view->position,view->scroll),1);
        if(absolute==(short)view->row_count){
            view->scroll=0;view->position=0;
            native_dictionary_PopulateList(window,0,0);
            DICT_BYTE(BBK_DICT_DIALOG_RAM(key_update))=1;
            return;
        }
        if((unsigned)next>=LIST_PAGE){
            view=list_view();
            int position=view->position,scroll=view->scroll;
            if((short)view->row_count<=sum32(sum32(position,scroll),1))return;
            native_dictionary_PopulateList(window,sum32(position,1),(int)(LIST_PAGE-1u));
        }else{
            view=list_view();
            if((unsigned)sum32(next,view->position)>=(unsigned)(int)(short)view->row_count)return;
            view->scroll=next;
        }
        return;
    }
    if(key==103u){
        int selected=selection(0);
        native_dictionary_lookup_view *view=list_view();
        if(sum32(view->position,view->scroll)==0){
            int count=(short)view->row_count;
            view->scroll=(int)native_runtime_unsigned_remainder((unsigned)difference32(count,1),LIST_PAGE);
            view=list_view();
            count=(short)view->row_count;
            if((unsigned)count<LIST_PAGE)view->position=0;
            else if(native_runtime_unsigned_remainder((unsigned)count,LIST_PAGE)){
                view=list_view();count=(short)view->row_count;
                unsigned remainder=native_runtime_unsigned_remainder((unsigned)count,LIST_PAGE);
                view->position=(int)((unsigned)count-remainder);
            }else{
                view=list_view();count=(short)view->row_count;
                unsigned remainder=native_runtime_unsigned_remainder((unsigned)count,LIST_PAGE);
                view->position=(int)((unsigned)count-remainder-LIST_PAGE);
            }
            view=list_view();
            native_dictionary_PopulateList(window,view->position,view->scroll);
            DICT_BYTE(BBK_DICT_DIALOG_RAM(key_update))=1;
        }else if(selected!=0){
            list_view()->scroll=difference32(selected,1);
        }else{
            int position=list_view()->position;
            if(position>0)native_dictionary_PopulateList(window,difference32(position,1),0);
        }
        return;
    }
    if(key==104u){
        int selected=selection(0);
        unsigned position=(unsigned)list_view()->position;
        unsigned page=LIST_PAGE;
        if(position>page)native_dictionary_PopulateList(window,(int)(position-page),selected);
        else native_dictionary_PopulateList(window,0,0);
        return;
    }
    if(key==109u){
        int selected=selection(0);
        native_dictionary_lookup_view *view=list_view();
        unsigned count=(unsigned)(int)(short)view->row_count;
        unsigned position=(unsigned)view->position,scroll=(unsigned)view->scroll,page=LIST_PAGE;
        if(count>position+scroll+page){
            native_dictionary_PopulateList(window,(int)(position+page),selected);
        }else{
            count=(unsigned)(int)(short)list_view()->row_count;page=LIST_PAGE;
            if(count<=page)return;
            native_dictionary_PopulateList(window,(int)(count-page),(int)(page-1u));
        }
    }
}

DICT_FN(native_dictionary_GetListRowText)
unsigned char *native_dictionary_GetListRowText(unsigned char *destination,unsigned row)
{
    (void)native_dictionary_ReadText((int)row,destination,800,1);
    return destination;
}

DICT_FN(native_dictionary_FormatListText)
int native_dictionary_FormatListText(unsigned char *destination,const unsigned char *source)
{
    while(*source){
        unsigned c=*source;
        if((unsigned char)(c-97u)<=25u || c-65u<=25u){
            *destination=*source;
        }else if(c==35u){
            *destination++=0xacu;*destination=0xf0u;
        }else if(c==37u){
            *destination++=0xacu;*destination=0xf1u;
        }else if(c-49u<=8u && (source[1]==0 || source[1]==44u || source[1]==40u)){
            *destination++=0xacu;*destination=(unsigned char)((unsigned)*source+182u);
        }else *destination=*source;
        ++source;++destination;
    }
    *destination=0;
    return 1;
}

DICT_FN(native_dictionary_PopulateList)
void native_dictionary_PopulateList(unsigned unused_window,int position,int scroll)
{
    (void)unused_window;
    native_dictionary_list_frame frame;
    (void)native_gui_SendMessage((int)LIST_CHILD,0xf184,0,0);
    frame.rows=list_view()->rows;
    unsigned page=LIST_PAGE;
    int rows;
    if((unsigned)position+page<=(unsigned)(int)(short)list_view()->row_count){
        rows=(int)page;
    }else{
        int count=(short)list_view()->row_count;
        page=LIST_PAGE;
        if(page>=(unsigned)count && position==0)rows=count;
        else{
            if(scroll<0){position=difference32(position,1);scroll=0;}
            rows=difference32((short)list_view()->row_count,position);
            if(rows>0 && scroll>difference32(rows,1))scroll=difference32(rows,1);
        }
    }
    /* Keep the signed row bound explicit. A C33 frame ADD can otherwise
     * overwrite the flags used to skip an empty or shortened page. */
    volatile int limit=rows;
    for(int i=0;i<limit;){
        unsigned row=*(unsigned*)((unsigned)frame.rows+((unsigned)position+(unsigned)i)*4u);
        frame.source[0]=0;
        ++i; /* Original increment is the CALL.D delay slot. */
        unsigned char *text=native_dictionary_GetListRowText(frame.source,row);
        (void)native_dictionary_FormatListText(frame.rendered,text);
        (void)native_gui_SendMessage((int)LIST_CHILD,0xf180,0,(unsigned)frame.rendered);
    }
    (void)native_gui_SendMessage((int)LIST_CHILD,0xf19e,(unsigned)scroll,0);
    native_dictionary_lookup_view *current=list_view();
    current->scroll=scroll;current->position=position;
}
