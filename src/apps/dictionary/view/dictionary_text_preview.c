/* SPDX-License-Identifier: Apache-2.0
 * 02043cd8..020444c2. The small pop-up definition window has a separate
 * word-wrapping algorithm from the full text viewer.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_catalog_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_textview.h"
#include "native_dictionary_configure.h"
#include "native_dictionary_key_list.h"
#include "native_dictionary_query_text.h"
int native_dictionary_FindFirstText(const char *,unsigned char *);
int native_dictionary_SearchWord(const char *);

typedef struct {
    unsigned line,x,y,font_height,height,width,lines;
    unsigned cursor;
    unsigned char ch;
} Preview;
_Static_assert(offsetof(Preview,cursor)==28 && offsetof(Preview,ch)==32,"preview cursor ABI");

static void newline(Preview *p)
{
    ++p->line;
    p->x=2;
    p->y+=p->font_height;
}

DICT_FN(native_dictionary_DrawPreviewSpan)
int native_dictionary_DrawPreviewSpan(int dc,const Preview *p,const signed char *s,int n)
{
    return native_gui_TextOutLen(dc,(int)p->x,(int)p->y,s,n);
}

DICT_FN(native_dictionary_DrawPreviewPair)
void native_dictionary_DrawPreviewPair(int window,int dc,Preview *p)
{
    signed char pair[3]={(signed char)p->ch,(signed char)TV_B(p->cursor+1),0};
    T_GUI_Extent size;
    native_gui_GetTextExtent(dc,pair,2,&size);
    if((int)(p->x+size.cx)>(int)p->width){
        newline(p);
        return; /* same pair will be tried again on the next line */
    }
    native_dictionary_DrawPreviewSpan(dc,p,pair,2);
    p->x+=size.cx;
    p->cursor+=2;
}

DICT_FN(native_dictionary_PreviewWordLength)
int native_dictionary_PreviewWordLength(unsigned cursor)
{
    unsigned count=0;
    for(;;++cursor,++count){
        unsigned c=TV_B(cursor);
        if(c-'a'>25u && c-'A'>25u)return (int)count;
    }
}

static int columns(Preview *p,unsigned pixels)
{
    return (int)native_runtime_map_divide(pixels,(unsigned)((int)p->font_height>>1));
}

DICT_FN(native_dictionary_DrawPreviewWord)
void native_dictionary_DrawPreviewWord(int window,int dc,Preview *p)
{
    signed char text[212];
    T_GUI_Extent size;
    text[0]=(signed char)p->ch;
    text[1]=0;
    int n=native_dictionary_PreviewWordLength(p->cursor);
    if(n>0){
        for(int i=0;i<n;++i)text[i]=(signed char)TV_B(p->cursor+(unsigned)i);
        text[n]=0;
    }
    if(n==0)n=1;
    native_gui_GetTextExtent(dc,text,n,&size);
    unsigned pixels=(unsigned)size.cx;
    if((int)(p->x+pixels)>(int)p->width){
        if((int)pixels>(int)p->width){
            native_dictionary_DrawPreviewSpan(dc,p,text,columns(p,p->width-p->x));
            pixels-=p->width-p->x;
            newline(p);
            /* The next source position uses the NEW line's left margin. */
            p->cursor+=columns(p,p->width-p->x);
            while((int)pixels>=(int)p->width){
                native_dictionary_DrawPreviewSpan(dc,p,(const signed char *)p->cursor,columns(p,p->width));
                pixels-=p->width;
                newline(p);
                p->cursor+=columns(p,p->width);
            }
            if((int)pixels>0){
                native_dictionary_DrawPreviewSpan(dc,p,(const signed char *)p->cursor,columns(p,pixels));
                p->x=pixels;
                p->cursor+=columns(p,pixels);
            }
            return;
        }
        newline(p);
    }
    native_dictionary_DrawPreviewSpan(dc,p,text,n);
    p->x+=pixels;
    p->cursor+=n;
}

DICT_FN(native_dictionary_PaintPreview)
void native_dictionary_PaintPreview(int window,int dc)
{
    Preview p;
    Rect rect;
    p.cursor=TV_POPUP_TEXT;p.line=0;p.x=2;p.y=0;
    native_gui_GetClientRect(window,(unsigned *)&rect);
    p.font_height=native_gui_FontHeight(dc);
    p.height=(unsigned)rect.bottom-rect.top+1;
    p.width=(unsigned)rect.right-rect.left+1;
    p.lines=native_runtime_map_divide(p.height,p.font_height);
    while((p.ch=TV_B(p.cursor))!=0){
        if(p.ch>=128)native_dictionary_DrawPreviewPair(window,dc,&p);
        else if(p.ch==9 || p.ch==13){
            if(p.ch==13 && TV_B(p.cursor-1)!=13)newline(&p);
            ++p.cursor;
        }else native_dictionary_DrawPreviewWord(window,dc,&p);
        if((int)(p.y+p.font_height)>(int)p.height)break;
    }
}

static void release_preview_font(void)
{
    if(TV_FONT(TV_POPUP_FONT)){
        native_gui_DestroyLogFont(TV_FONT(TV_POPUP_FONT));
        TV_FONT(TV_POPUP_FONT)=0;
    }
}

DICT_FN(native_dictionary_PreviewProc)
int native_dictionary_PreviewProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        release_preview_font();
        TV_FONT(TV_POPUP_FONT)=native_gui_SetHdcFont((int)dc,0);
        native_dictionary_PaintPreview(window,(int)dc);
        native_gui_EndPaint(window,dc);
        break;
    }
    case 16:{
        unsigned key=(unsigned short)wp;
        if(key==1 || key==28 || (key>=0x67 && key<=0x6a) || key==0x6c || key==0x6d){
            native_gui_SendMessage(native_gui_GetHosting(window),16,wp,0);
            return 0;
        }
        break;
    }
    case 49:
        release_preview_font();
        native_gui_ShowWindow(window,0);
        native_gui_InvalidateRect(TV_W(TV_ROOT),0,1);
        break;
    case 0x66:
        release_preview_font();
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_CreatePreview)
int native_dictionary_CreatePreview(int host)
{
    native_gui_main_create c;
    c.style=0x8100000;c.exstyle=0;c.caption=BBK_DICT_FILES_ROM(class_name);
    c.menu=0;c.icon=0;
    c.callback=native_dictionary_PreviewProc;
    c.left=0;c.top=0;c.right=0;c.bottom=0;
    c.background=native_gui_GetSysPixelIndex(15);
    c.additional_data=0;c.host=host;
    int window=(int)native_gui_CreateMainWindow(&c);
    return window==-1 ? 0 : window;
}

static void definition(const char *source,native_dictionary_source_record *record,int row,
                       unsigned char *term,unsigned char *out,unsigned missing)
{
    *out++=9;
    native_dictionary_FormatListText(out,term);
    out+=native_runtime_strlen((unsigned)out);
    *out++=9;
    *out++=13;
    native_dictionary_LoadConfiguration(source,record,1);
    native_dictionary_ActivateSource(record);
    native_dictionary_ReadText(row,out,0x5000,1);
    if(!*out)native_runtime_memcpy((unsigned)out,missing,19);
}

DICT_FN(native_dictionary_LookupExactText)
unsigned native_dictionary_LookupExactText(const char *source,const char *query,unsigned char *out)
{
    unsigned char term[120];
    native_dictionary_source_record record;
    native_runtime_memset((unsigned)term,0,sizeof term);
    if(!(unsigned char)native_dictionary_LoadConfiguration(source,&record,0))return 0;
    native_dictionary_ActivateSource(&record);
    int row=native_dictionary_FindFirstText(query,term);
    if(row==-1)return 0;
    definition(source,&record,row,term,out,BBK_DICT_ERRORS_ROM(no_english));
    return 1;
}

static int find_stem(char *stem,unsigned query,unsigned n)
{
    native_runtime_strncpy((unsigned)stem,query,n);
    return native_dictionary_SearchWord(stem);
}

DICT_FN(native_dictionary_LookupInflectedText)
unsigned native_dictionary_LookupInflectedText(const char *source,const char *query,unsigned char *out)
{
    unsigned char term[100];
    char stem[100];
    native_dictionary_source_record record;
    native_runtime_memset((unsigned)term,0,sizeof term);
    native_runtime_memset((unsigned)stem,0,sizeof stem);
    unsigned start=(unsigned)query;
    unsigned n=(unsigned char)native_runtime_strlen(start);
    if(!(unsigned char)native_dictionary_LoadConfiguration(source,&record,0))return 0;
    native_dictionary_ActivateSource(&record);
    unsigned end=start+n;
    int row=-1;
    /* Stock looks behind end even for very short strings and reuses the
     * same stem buffer without clearing it between the s/es and d/ed tests. */
    if(TV_B(end-1)=='s'){
        row=find_stem(stem,start,n-1);
        if(row==-1 && TV_B(end-2)=='e' && TV_B(end-1)=='s')row=find_stem(stem,start,n-2);
    }
    if(row==-1 && TV_B(end-1)=='d'){
        row=find_stem(stem,start,n-1);
        if(row==-1 && TV_B(end-2)=='e' && TV_B(end-1)=='d')row=find_stem(stem,start,n-2);
    }
    if(row==-1 && TV_B(end-3)=='i' && TV_B(end-2)=='n' && TV_B(end-1)=='g')
        row=find_stem(stem,start,n-3);
    if(row==-1 || !(unsigned char)native_dictionary_LoadConfiguration(source,&record,0))return 0;
    native_dictionary_ActivateSource(&record);
    native_dictionary_ReadText(row,term,100,1);
    definition(source,&record,row,term,out,BBK_DICT_FILES_ROM(no_english));
    return 1;
}

DICT_FN(native_dictionary_LookupPreview)
void native_dictionary_LookupPreview(int window,int px,int py,const char *query)
{
    unsigned short x=(unsigned short)((unsigned)px+5);
    unsigned short y=(unsigned short)((unsigned)py+20);
    if((int)(x+100)>(int)(TV_W(BBK_SCREEN_WIDTH_ADDR)-1))x=(unsigned short)(TV_H(BBK_SCREEN_WIDTH_ADDR)-102);
    if((int)(y+100)>(int)(TV_W(BBK_SCREEN_HEIGHT_ADDR)-22))y=(unsigned short)(y-105);
    if(!(TV_W(BBK_DICT_MENU_ADDR(installed))&4))return;
    const char *source=(const char *)BBK_DICT_FILES_ROM(longman_file);
    unsigned char *out=(unsigned char *)TV_POPUP_TEXT;
    if(native_dictionary_LookupExactText(source,query,out) ||
       native_dictionary_LookupInflectedText(source,query,out))
        native_gui_MoveWindow(window,x,y,100,100,1);
}
