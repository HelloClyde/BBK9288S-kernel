/* SPDX-License-Identifier: Apache-2.0
 * 0204fd28. DictView always measures with the current DC, including
 * embedded symbol replacements. The old view offset is local to state.
 */
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_dictview.h"

static unsigned measure(int dc,const unsigned char *text,unsigned length)
{
    T_GUI_Extent size;
    native_gui_GetTextExtent(dc,(const signed char *)text,(int)length,&size);
    return (unsigned)size.cx;
}

static void add_offset(unsigned state)
{
    unsigned hidden=TV_W(BBK_DICT_TEXT_RAM(hidden));
    unsigned next=TV_W(TV_LINE_COUNT);
    TV_W(BBK_DICT_PAGE_AT(state,line_offsets)+next*4)=hidden ? ~0u : TV_W(BBK_DICT_PAGE_AT(state,offset));
    TV_W(TV_LINE_COUNT)=next+1;
}

/* The second output is a word the original routine never assigned plus
 * one. Both callers at 02052c1c and 02052cf0 consume only lines. The original
 * frame is 16+348 bytes, with the word at offset 16+72 (S-276). */
void native_dictionary_LayoutDictView_body(int,int,int *,int *,unsigned);

/* C33 reserves the outgoing fifth argument at entry SP - 4 before
 * this read. Capture the additional 272 bytes below that slot in R4
 * without exposing an indeterminate C object. The paired SP changes
 * are confined to the CPU read. The compiler stores the fifth argument,
 * calls the typed body, releases its slot and returns to the caller. */
__attribute__((used,noinline,section(".c_native_dictionary_LayoutDictView")))
void native_dictionary_LayoutDictView(int window,int dc,int *lines,int *secondary)
{
    register unsigned prior_word __asm__("r4");
    __asm__ volatile("sub %%sp, 68\n"
                     "ld.w %0, [%%sp+0]\n"
                     "add %%sp, 68" : "=r"(prior_word) :: "memory");
    native_dictionary_LayoutDictView_body(window,dc,lines,secondary,prior_word);
}

__attribute__((used,noinline,section(".c_body_native_dictionary_LayoutDictView")))
void native_dictionary_LayoutDictView_body(int window,int dc,int *lines,int *secondary,
                                           unsigned prior_word)
{
    unsigned state=native_gui_GetWindowAdditionalData(window);
    unsigned cursor=TV_W(BBK_DICT_PAGE_AT(state,text)),line=0,x=0;
    Rect client;
    native_gui_GetClientRect(window,(unsigned *)&client);
    unsigned font=native_gui_FontHeight(dc);
    unsigned height=(unsigned)client.bottom-client.top+1;
    unsigned width=(unsigned)client.right-client.left+1;
    TV_H(BBK_DICT_PAGE_AT(state,page_lines))=(unsigned short)native_runtime_signed_divide(height,font);
    TV_W(TV_LINE_COUNT)=0;
    TV_W(BBK_DICT_PAGE_AT(state,offset))=0;
    TV_W(BBK_DICT_PAGE_AT(state,line_offsets))=0;
    TV_W(TV_LINE_COUNT)=1;
    for(unsigned char ch;(ch=TV_B(cursor))!=0;){
        if(TV_B(DV_REPOSITION) && cursor==TV_W(BBK_DICT_PAGE_AT(state,visible_text))){
            TV_H(BBK_DICT_PAGE_AT(state,first_line))=(unsigned short)line;
            TV_B(DV_REPOSITION)=0;
        }
        if(ch==9 || ch==13){
            unsigned advance=ch==13 && TV_B(cursor-1)!=13;
            ++cursor;
            ++TV_W(BBK_DICT_PAGE_AT(state,offset));
            if(advance){
                ++line;x=0;
                add_offset(state);
            }
            if(ch==9)TV_W(BBK_DICT_TEXT_RAM(hidden))=!TV_W(BBK_DICT_TEXT_RAM(hidden));
            continue;
        }
        unsigned length,pixels,current;
        if(ch>=128 && ch!=255){
            unsigned char pair[3]={ch,TV_B(cursor+1),0};
            current=native_gui_GetWindowAdditionalData(window);
            length=2;
            pixels=measure(dc,pair,2);
        }else if(ch==255){
            unsigned slot=TV_B(cursor+1)&7;
            if(slot)--slot;
            current=native_gui_GetWindowAdditionalData(window);
            unsigned sym=TV_W(BBK_DICT_PAGE_AT(current,symbol_table))+20*slot;
            /* The two original attribute branches have identical metrics. */
            (void)TV_B(sym+9);
            unsigned source=TV_W(sym+4);
            pixels=measure(dc,(const unsigned char *)source,TV_B(sym+8));
            length=4;
        }else{
            current=native_gui_GetWindowAdditionalData(window);
            unsigned char word[212];
            word[0]=ch;word[1]=0;
            length=0;
            for(;;++length){
                unsigned c=TV_B(cursor+length);
                if(c-'a'>25u && c-'A'>25u)break;
            }
            if(length){
                for(unsigned i=0;i<length;++i)word[i]=TV_B(cursor+i);
                word[length]=0;
            }else length=1;
            pixels=measure(dc,word,length);
            if(x+pixels>width && pixels>width){
                if(x){++line;x=0;add_offset(current);}
                do{
                    ++line;
                    x=0;
                    cursor+=native_runtime_signed_divide(width,font>>1);
                    TV_W(BBK_DICT_PAGE_AT(current,offset))+=native_runtime_signed_divide(width,font>>1);
                    add_offset(current);
                    length-=native_runtime_signed_divide(width,font>>1);
                    if((int)length<=0)break;
                    T_GUI_Extent size;
                    native_gui_GetTextExtent(dc,(const signed char *)cursor,(int)length,&size);
                    pixels=(unsigned)size.cx;
                }while(pixels>=width);
                if((int)length>0){
                    x=pixels;
                    cursor+=length;
                    TV_W(BBK_DICT_PAGE_AT(current,offset))+=length;
                }
                continue;
            }
        }
        if(x+pixels>width){
            ++line;
            add_offset(current);
            x=0;
        }else{
            x+=pixels;
            cursor+=length;
            TV_W(BBK_DICT_PAGE_AT(current,offset))+=length;
        }
    }
    *lines=(int)(line+1);
    *secondary=(int)(prior_word+1);
    if((int)TV_H(BBK_DICT_PAGE_AT(state,first_line))>=(int)(line+1))
        TV_H(BBK_DICT_PAGE_AT(state,first_line))=(unsigned short)((unsigned short)*lines-TV_H(BBK_DICT_PAGE_AT(state,page_lines)));
}

