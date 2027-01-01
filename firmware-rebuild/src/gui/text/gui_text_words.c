/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_text_font.h"
_Static_assert(offsetof(TextDevFont,charset_ops)==92 &&
               offsetof(TextCharsetOps,pos_first_char)==44 &&
               offsetof(TextCharsetOps,len_first_substr)==36 &&
               offsetof(TextCharsetOps,get_next_word)==40,"original charset dispatch");
_Static_assert(sizeof(T_GUI_WordInfo)==12 && offsetof(T_GUI_WordInfo,delimiter)==4 &&
               offsetof(T_GUI_WordInfo,nr_delimiters)==8,"WordInfo layout");

/* The charset callback sets the three named fields. Avoid copying
 * transient stack data in the three padding bytes of the SDK record.
 * A nonempty segment must consume bytes for the native loop to progress. */
TEXT_FN(native_gui_GetTextWordInfo)
int native_gui_GetTextWordInfo(TextLogFont *font,const signed char *input,int length,
                               int *positions,T_GUI_WordInfo *output)
{
    /* 02027d08 keeps its scratch record 44 bytes below the entry SP.
     * The four following slots hold the original values across callbacks. */
    struct {
        T_GUI_WordInfo word;
        int length;
        int *positions;
        TextDevFont *single,*multi;
    } frame;
    _Static_assert(sizeof frame==28,"original word scan frame");
    __builtin_memset(&frame.word,0,sizeof frame.word);
    frame.length=length;
    frame.positions=positions;
    frame.single=font->sbc_devfont;
    frame.multi=font->mbc_devfont;
    const unsigned char *cursor=(const unsigned char *)input;
    unsigned count=0,remaining=(unsigned)length;
    while(remaining){
        unsigned run=remaining;
        TextDevFont *device=frame.single;
        if(frame.multi){
            int offset=frame.multi->charset_ops->pos_first_char(cursor,(int)remaining);
            if(offset>0)run=(unsigned)offset;
            else if(!offset){
                device=frame.multi;
                run=(unsigned)frame.multi->charset_ops->len_first_substr(cursor,(int)remaining);
            }
        }
        while(run){
            device->charset_ops->get_next_word(cursor,(int)run,&frame.word);
            if(frame.positions)frame.positions[count]=(int)((unsigned)frame.length-remaining);
            if(output)__builtin_memcpy(&output[count],&frame.word,sizeof frame.word);
            ++count;
            unsigned step=(unsigned)frame.word.len+(unsigned)frame.word.nr_delimiters;
            run-=step;remaining-=step;cursor+=step;
        }
    }
    return (int)count;
}
