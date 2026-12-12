/* SPDX-License-Identifier: Apache-2.0
 * Full original336-instruction builder/modal/window policy in ordinary C. */
#include "native_dictionary_dialog.h"
#define DIALOG_CHILD DICT_WORD(0x22f6c94u)
#define DIALOG_RESULT DICT_WORD(0x22f6d8cu)
#define DIALOG_WP DICT_WORD(0x22f6d90u)
#define DIALOG_LP DICT_WORD(0x22f6d94u)
#define DIALOG_FORCE DICT_BYTE(0x2387e54u)
#define DIALOG_KEY_UPDATE DICT_BYTE(0x2387e55u)
#define DIALOG_FONT DICT_WORD(0x2387e58u)
#define DIALOG_SNAPSHOT DICT_WORD(0x2387e80u)
static __attribute__((always_inline)) inline native_dictionary_lookup_view *dialog_view(void)
{return(native_dictionary_lookup_view*)DICT_WORD(0x22f6c98u);}
static __attribute__((always_inline)) inline int dialog_add(int a,int b)
{return(int)((unsigned)a+(unsigned)b);}

DICT_FN(native_dictionary_BuildLookupWindow)
void native_dictionary_BuildLookupWindow(volatile native_gui_main_create *create)
{
    create->style=0x28000000u;
    create->exstyle=0;
    create->caption=(unsigned)dialog_view()->caption;
    create->menu=0;
    create->icon=0;
    create->callback=native_dictionary_LookupWindowProc;
    create->left=0;
    create->top=0;
    create->right=(int)DICT_WORD(0x23806d4u);
    create->bottom=(int)(DICT_WORD(0x23806d8u)-21u);
    create->background=native_gui_GetSysPixelIndex(15);
    create->additional_data=0;
    create->host=0;
}

DICT_FN(native_dictionary_RunLookupView)
int native_dictionary_RunLookupView(native_dictionary_lookup_view *view)
{
    native_gui_main_create create;
    native_message message;
    DICT_WORD(0x22f6c98u)=(unsigned)view;
    native_dictionary_BuildLookupWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    while(native_gui_GetMessage(&message,window)){
        (void)native_gui_TranslateMessage(&message);
        (void)native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    (void)dictionary_dialog_ClearParentQueue((unsigned)view->parent);
    (void)native_gui_PostMessage(view->parent,(int)DIALOG_RESULT,DIALOG_WP,DIALOG_LP);
    unsigned snapshot=DIALOG_SNAPSHOT;
    if(snapshot){
        dictionary_dialog_RestoreSnapshot(snapshot);
        if(DIALOG_RESULT!=0x7fc){
            native_runtime_free(DIALOG_SNAPSHOT);
            DIALOG_SNAPSHOT=0;
        }
    }
    /* Original reloads the global, not the original R1 argument. It leaves
     * that global pointing into the caller frame after this function returns. */
    native_dictionary_lookup_view *current=dialog_view();
    return dialog_add(current->position,current->scroll);
}

DICT_FN(native_dictionary_LookupWindowProc)
int native_dictionary_LookupWindowProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0x60){
        unsigned child=native_gui_CreateWindowEx(0x22067ccu,0x22067d4u,
            0x08108001u,0,0x78u,1,1,158,184,(unsigned)window,0);
        DIALOG_CHILD=child;
        (void)native_gui_SetFocus(child);
        native_gui_rectangle rectangle;
        (void)native_gui_GetClientRect(DIALOG_CHILD,(unsigned*)&rectangle);
        int first=native_gui_SendMessage((int)DIALOG_CHILD,0xf1b2,0,0);
        int second=native_gui_SendMessage((int)DIALOG_CHILD,0xf1a1,0,0);
        unsigned height=(unsigned)rectangle.bottom-(unsigned)rectangle.top;
        unsigned divisor=(unsigned)second+(unsigned)first;
        DICT_WORD(0x2387e50u)=native_runtime_map_divide(height,divisor);
        native_dictionary_lookup_view *current=dialog_view();
        dictionary_dialog_PopulateList((unsigned)window,current->position,current->scroll);
    }else if(message==0xb1){
        char text[50];
        (void)native_runtime_memset((unsigned)text,0,50);
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        unsigned font=DIALOG_FONT;
        if(font){
            native_gui_DestroyLogFont((struct T_GUI_LogFont*)font);
            DIALOG_FONT=0;
        }
        DIALOG_FONT=(unsigned)native_gui_SetHdcFont((int)dc,0);
        native_dictionary_lookup_view *current=dialog_view();
        int position=dialog_add(dialog_add(current->position,current->scroll),1);
        int count=(short)current->row_count;
        (void)native_runtime_sprintf(text,(const char*)0x22067d8u,position,count);
        (void)native_gui_TextOutLen((int)dc,22,186,(const signed char*)text,-1);
        native_gui_EndPaint((unsigned)window,dc);
    }else if(message==0x10){
        dictionary_dialog_HandleListKey((unsigned)window,wp,lp);
        native_gui_UpdateWindow((unsigned)window,1);
        if(DIALOG_KEY_UPDATE){DIALOG_KEY_UPDATE=0;return 0;}
    }else if(message==0x7fd){
        dictionary_dialog_OpenNested((unsigned)window,(void*)DICT_WORD(0x22f5c78u));
    }else if(message==0x7fc){
        DIALOG_FORCE=1;
        unsigned snapshot=DIALOG_SNAPSHOT;
        if(snapshot){
            native_runtime_free(snapshot);
            DIALOG_SNAPSHOT=0;
        }
        DIALOG_SNAPSHOT=dictionary_dialog_AllocateSnapshot();
        DIALOG_RESULT=0x7fc;
        DIALOG_WP=wp;
        DIALOG_LP=lp;
        int scroll=native_gui_SendMessage((int)DIALOG_CHILD,0xf19f,0,0);
        dialog_view()->scroll=scroll;
        (void)native_gui_SendMessage(window,0x66,0,0);
    }else if(message==0x120){
        if((unsigned short)wp==0x78u && (wp>>16)==7u){
            DIALOG_FORCE=1;
            int scroll=native_gui_SendMessage((int)DIALOG_CHILD,0xf19f,0,0);
            dialog_view()->scroll=scroll;
            DIALOG_RESULT=0x10;
            DIALOG_WP=wp;
            DIALOG_LP=lp;
            (void)native_gui_PostMessage(window,0x66,0,0);
        }
    }else if(message==0x7fe){
        DIALOG_RESULT=0x7fe;
        DIALOG_WP=wp;
        DIALOG_LP=lp;
        DIALOG_FORCE=1;
        (void)native_gui_PostMessage(window,0x66,0,0);
        int scroll=native_gui_SendMessage((int)DIALOG_CHILD,0xf19f,0,0);
        dialog_view()->scroll=scroll;
    }else if(message==0x66){
        if(!DIALOG_FORCE){
            DIALOG_RESULT=0x10;
            DIALOG_WP=1;
            DIALOG_LP=lp;
        }else DIALOG_FORCE=0;
        (void)native_gui_DestroyControl(DIALOG_CHILD);
        native_gui_DestroyLogFont((struct T_GUI_LogFont*)DIALOG_FONT);
        DIALOG_FONT=0;
        (void)native_gui_DestroyMainWindow((unsigned)window);
        (void)native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
