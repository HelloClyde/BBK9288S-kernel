/* SPDX-License-Identifier: Apache-2.0
 * Factory text viewer layout, measured independently from its paint pass.
 */
#include "native_dictionary_resource_rom.h"
#include "native_hdc_font_state.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_textview.h"

DICT_FN(native_dictionary_OpenTextIme)
void native_dictionary_OpenTextIme(int window)
{
    for(unsigned kind=0;kind<2;++kind){
        if(TV_B(TV_LANGUAGE)!=kind)continue;
        native_gui_SetImeFilter(kind ? 0x1ce : 0x1c1);
        native_gui_SetCurIme(0x100);
        native_gui_OpenImeWindow(window);
        if(TV_B(TV_RESTORE_IME)){
            native_gui_SetCurIme(TV_I(TV_SAVED_IME));
            TV_B(TV_RESTORE_IME)=0;
        }else native_gui_SetCurIme(0x100);
    }
}

DICT_FN(native_dictionary_ClassifyTextPair)
unsigned native_dictionary_ClassifyTextPair(const unsigned char *s)
{
    if((*s&0xf0u)!=0xa0u)return 0;
    unsigned code=((unsigned)s[0]<<8)|s[1];
    if(code==0xacf1u)return 2;
    return (code>=0xaaa1 && code<=0xaabf) ||
           (code>=0xaae1 && code<=0xabb3 && s[1]>0xa0) ||
           (code>=0xabc0 && code<=0xabc7) ||
           (code>=0xabcd && code<=0xabd7) ||
           (code>=0xabdc && code<=0xadc3 && s[1]>0xa0) ||
           (code>=0xafcb && code<=0xaff2) ||
           (code>=0xa456 && code<=0xa45c) ||
           (code>=0xa468 && code<=0xa471) ||
           (code>=0xa474 && code<=0xa483) ||
           (code>=0xa48c && code<=0xa491);
}

static unsigned text_width(const unsigned char *s,unsigned len)
{
    unsigned width=0;
    if((int)len<=0)len=native_runtime_strlen((unsigned)s);
    while(len){
        if(*s<128){
            --len;++s;
            width+=TV_B(BBK_DICT_SPEECH_ROM(font_widths)+BBK_LAST_HDC_FONT);
        }else{
            unsigned cls=native_dictionary_ClassifyTextPair(s);
            width+=TV_B(BBK_DICT_SPEECH_ROM(font_heights)+BBK_LAST_HDC_FONT)>>cls;
            len-=2;s+=2;
        }
    }
    return width;
}

static void add_offset(unsigned state)
{
    unsigned hidden=TV_W(BBK_DICT_TEXT_RAM(hidden));
    unsigned next=TV_W(TV_LINE_COUNT);
    TV_W(BBK_DICT_PAGE_AT(state,line_offsets)+next*4)=hidden ? ~0u : TV_W(BBK_DICT_PAGE_AT(state,offset));
    TV_W(TV_LINE_COUNT)=next+1;
}

/* The second output is a word the original routine never assigned plus
 * one. Its caller at 02054e12 only consumes the first output. The original
 * frame is 16+360 bytes, with the word at offset 16+72 (S-288). */
void native_dictionary_LayoutTextView_body(int,int,int *,int *,unsigned);

/* C33 reserves the outgoing fifth argument at entry SP - 4 before
 * this read. Capture the additional 284 bytes below that slot in R4
 * without exposing an indeterminate C object. The paired SP changes
 * are confined to the CPU read. The compiler stores the fifth argument,
 * calls the typed body, releases its slot and returns to the caller. */
__attribute__((used,noinline,section(".c_native_dictionary_LayoutTextView")))
void native_dictionary_LayoutTextView(int window,int dc,int *lines,int *secondary)
{
    register unsigned prior_word __asm__("r4");
    __asm__ volatile("sub %%sp, 71\n"
                     "ld.w %0, [%%sp+0]\n"
                     "add %%sp, 71" : "=r"(prior_word) :: "memory");
    native_dictionary_LayoutTextView_body(window,dc,lines,secondary,prior_word);
}

__attribute__((used,noinline,section(".c_body_native_dictionary_LayoutTextView")))
void native_dictionary_LayoutTextView_body(int window,int dc,int *lines,int *secondary,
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
        if(TV_B(BBK_DICT_TEXT_RAM(face))!=TV_B(BBK_DICT_TEXT_RAM(previous_face))){
            unsigned old=TV_W(TV_VIEW);
            if(old && cursor==TV_W(BBK_DICT_PAGE_AT(old,visible_text))){
                TV_H(BBK_DICT_PAGE_AT(state,first_line))=(unsigned short)line;
                TV_B(BBK_DICT_TEXT_RAM(previous_face))=TV_B(BBK_DICT_TEXT_RAM(face));
            }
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
            pixels=text_width(pair,2);
        }else if(ch==255){
            unsigned slot=TV_B(cursor+1)&7;
            if(slot)--slot;
            current=native_gui_GetWindowAdditionalData(window);
            unsigned sym=TV_W(BBK_DICT_PAGE_AT(current,symbol_table))+20*slot;
            /* The two original attribute branches have identical metrics. */
            (void)TV_B(sym+9);
            unsigned source=TV_W(sym+4);
            pixels=text_width((const unsigned char *)source,TV_B(sym+8));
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
            pixels=text_width(word,length);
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
