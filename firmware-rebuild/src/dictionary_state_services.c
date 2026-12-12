/* Original dictionary state/resource services; original quirks preserved. */
#include "native_dictionary_services.h"
#include "native_gui_fillbox.h"
void dictionary_backend_InitializeSearchRows(void *);
void native_dictionary_ReadConfig(int);
void native_dictionary_ResetViewState(void);
void native_dictionary_ReleaseViewBuffer(void);
void native_dictionary_CloseConfig(void);
int native_dictionary_ErrorMessage(const char *);
void native_dictionary_FillBackground(int,int,int,int,int,unsigned);

DICT_FN(native_dictionary_ResetViewState)
void native_dictionary_ResetViewState(void)
{
    DICT_WORD(0x22e4394u)=0;DICT_BYTE(0x2386b68u)=0;
    DICT_WORD(0x22e37d4u)=0;DICT_WORD(0x2386b64u)=0;
    DICT_WORD(0x22e4420u)=0;DICT_WORD(0x22e441cu)=0;
}

DICT_FN(native_dictionary_ReleaseViewBuffer)
void native_dictionary_ReleaseViewBuffer(void)
{if(DICT_WORD(0x22e4394u)){native_runtime_free(DICT_WORD(0x22e4394u));DICT_WORD(0x22e4394u)=0;}}

DICT_FN(native_dictionary_ErrorMessage)
int native_dictionary_ErrorMessage(const char *text)
{return native_gui_MessageBox(0,(const signed char *)text,(const signed char *)0x22053e4u,0);}

DICT_FN(native_dictionary_FillBackground)
void native_dictionary_FillBackground(int dc,int x,int y,int width,int height,unsigned color)
{(void)native_gui_SetBrushColor((unsigned)dc,color);native_gui_FillBox(dc,x,y,width,height);}

DICT_FN(native_dictionary_ReadConfig)
void native_dictionary_ReadConfig(int window)
{
    DICT_WORD(0x2387b28u)=(unsigned)native_fs_fopen((const char *)0x22063fcu,(const char *)0x22063c8u);
    if(!DICT_WORD(0x2387b28u)){
        if(DICT_BYTE(0x2387bc6u)&&DICT_DC)
            native_dictionary_FillBackground((int)DICT_DC,0,0,(int)DICT_WORD(0x23806d4u),(int)DICT_WORD(0x23806d8u),native_gui_GetSysPixelIndex(15));
        (void)native_gui_MessageBox(window,(const signed char *)0x220641cu,(const signed char *)0x2206324u,0x100000u);
    }else{
        (void)native_fs_fread((void *)0x22f5c2cu,1,64,(struct u_FAT_FILE *)DICT_WORD(0x2387b28u));
        unsigned saved=DICT_WORD(0x22f5c34u);
        DICT_WORD(0x22f5c34u)=DICT_WORD(0x22f5c38u);DICT_WORD(0x22f5c38u)=saved;
    }
}

DICT_FN(native_dictionary_CloseConfig)
void native_dictionary_CloseConfig(void)
{if(DICT_WORD(0x2387b28u)){(void)native_fs_fclose((struct u_FAT_FILE *)DICT_WORD(0x2387b28u));DICT_WORD(0x2387b28u)=0;}}

DICT_FN(native_dictionary_Reset)
void native_dictionary_Reset(void)
{
    DICT_BYTE(0x238739au)=0;DICT_WORD(0x23874a4u)=0;
    DICT_WORD(0x22e951cu)=0;DICT_BYTE(0x23874a8u)=0;DICT_BYTE(0x2387494u)=8;
    (void)native_runtime_memset(0x2386d80u,0,520);
    (void)native_runtime_memset(0x2386f88u,0,520);
    (void)native_runtime_memset(0x2387190u,0,520);
    (void)native_runtime_memset(0x2386d80u,0,520);
    DICT_WORD(0x2386d78u)=native_runtime_malloc(0x5000);
    if(!DICT_WORD(0x2386d78u))(void)native_dictionary_ErrorMessage((const char *)0x22063ccu);
    else (void)native_runtime_memset(DICT_WORD(0x2386d78u),0,0x5000);
    DICT_WORD(0x2386d74u)=native_runtime_malloc(50);
    if(!DICT_WORD(0x2386d74u))(void)native_dictionary_ErrorMessage((const char *)0x22063e4u);
    else (void)native_runtime_memset(DICT_WORD(0x2386d74u),0,50);
    DICT_BYTE(0x2387bc6u)=1;native_dictionary_ReadConfig((int)DICT_WINDOW);DICT_BYTE(0x2387bc6u)=0;
    native_dictionary_ResetViewState();DICT_WORD(0x2387b34u)=1;
}

DICT_FN(native_dictionary_ReleaseBuffers)
int native_dictionary_ReleaseBuffers(void)
{
    native_runtime_free(DICT_WORD(0x2386944u));native_runtime_free(DICT_WORD(0x2386948u));
    DICT_WORD(0x2386944u)=0;DICT_WORD(0x2386948u)=0;
    if(DICT_WORD(0x2386b54u)){
        (void)native_fs_fclose((struct u_FAT_FILE *)DICT_WORD(0x2386b54u));DICT_WORD(0x2386b54u)=0;
        (void)native_runtime_memset(0x238694cu,0,520);
    }
    (void)native_runtime_memset(0x22e30ccu,0,128);(void)native_runtime_memset(0x22e314cu,0,128);
    return 1;
}

DICT_FN(native_dictionary_ReleaseView)
void native_dictionary_ReleaseView(void)
{
    if(DICT_WORD(0x2386b64u)){
        (void)native_fs_fclose((struct u_FAT_FILE *)DICT_WORD(0x2386b64u));DICT_WORD(0x2386b64u)=0;
        (void)native_runtime_memset(0x2386b6cu,0,520);
    }
    native_dictionary_ReleaseViewBuffer();
}

DICT_FN(native_dictionary_Cleanup)
void native_dictionary_Cleanup(int mode)
{
    native_runtime_free(DICT_WORD(0x2386d78u));DICT_WORD(0x2386d78u)=0;
    native_runtime_free(DICT_WORD(0x2386d74u));DICT_WORD(0x2386d74u)=0;
    if(DICT_WORD(0x22e951cu))native_runtime_free(DICT_WORD(0x22e951cu));
    /* Original leaves22E951C dangling after free; do not conceal this quirk. */
    if(mode!=2){
        native_gui_ReleaseDC((volatile struct native_gui_device_context *)DICT_DC);
        (void)native_gui_DestroyMainWindow(DICT_WINDOW);native_gui_MainWindowCleanup(DICT_WINDOW);
    }
    if(DICT_WORD(0x2387e9cu)){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_WORD(0x2387e9cu));DICT_WORD(0x2387e9cu)=0;}
    if(DICT_FONT){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_FONT);DICT_FONT=0;}
    native_dictionary_CloseConfig();
}

DICT_FN(native_dictionary_SearchInitialize)
int native_dictionary_SearchInitialize(void)
{
    if(!DICT_WORD(0x2387b34u)||DICT_WORD(0x23874a4u)||DICT_WORD(0x22e951cu))return 1;
    unsigned pointer=native_runtime_malloc(0x5a00u);DICT_WORD(0x22e951cu)=pointer;
    if(!pointer){(void)native_dictionary_ErrorMessage((const char *)0x2206440u);DICT_WORD(0x23874a4u)=0;return -1;}
    (void)native_runtime_memset(pointer,0,0x5a00u);dictionary_backend_InitializeSearchRows((void *)pointer);return 1;
}
