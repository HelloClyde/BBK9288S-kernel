/* SPDX-License-Identifier: Apache-2.0 - IME hit regions and composition pages.
 * Unvalidated ordinary C draft. Original invalid-mode paths used uninitialized
 * saved values. Unsupported modes use a defined ten-cell page in this C view;
 * ordinary comparisons are restricted to the original supported IME modes. */
#include "native_ime_state_ram.h"
#include "native_ime_input.h"
#include "native_gui_hit_test.h"
#include "native_gui_ime.h"
#include "native_runtime_integer.h"
#include "native_runtime_bytes.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define KW(a) (*(volatile unsigned*)(a))
#define KI(a) (*(volatile int*)(a))
#define KB(a) (*(volatile unsigned char*)(a))
#define KH(a) (*(volatile unsigned short*)(a))
static int quotient(int value,int divisor)
{return(int)native_runtime_map_divide((unsigned)value,(unsigned)divisor);}
static int point_in(int x,int y,unsigned rectangle)
{return native_gui_hit_inclusive(rectangle,x,y);}

FN(native_gui_ime_AdjustY)
int native_gui_ime_AdjustY(unsigned unused,unsigned short *y)
{
    (void)unused;unsigned origin,maximum;
    switch(KW(IME_MODE_ADDR(mode))){
    case BIM_IME_PINYIN:case BIM_IME_WUBI:case BIM_IME_BIHUA:origin=IME_CODE_TOP;maximum=IME_LAST_INPUT_Y-IME_CODE_TOP;break;
    case BIM_IME_ENGLISH:case BIM_IME_SHUZI:case BIM_IME_FUHAO:origin=IME_KEYBOARD_TOP;maximum=IME_LAST_INPUT_Y-IME_KEYBOARD_TOP;break;
    case BIM_IME_SHOUXIE:origin=IME_PEN_TOP;maximum=IME_LAST_INPUT_Y-IME_PEN_TOP;break;
    case BIM_IME_QPSHOUXIE:origin=IME_FULL_PEN_TOP;maximum=IME_LAST_INPUT_Y-IME_FULL_PEN_TOP;break;
    default:return -1;
    }
    unsigned short local=(unsigned short)(*y-origin);
    /* Every panel accepts screen Y through 218 inclusive. Keep the
     * original halfword wrap when the pointer is above the panel. */
    if(local>maximum)return -1;
    *y=local;
    return 0;
}

FN(native_gui_ime_FindCurrent)
unsigned native_gui_ime_FindCurrent(unsigned char related)
{
    if(related==BKI_IME_LIANXIANG)return native_gui_ime_FindRelated(KH(IME_MODE_ADDR(selection)),IME_MODE_ADDR(count));
    switch(KW(IME_MODE_ADDR(mode))){
    case BKI_IME_NONE:case BIM_IME_ENGLISH:return 1;
    case BIM_IME_PINYIN:return native_gui_ime_FindPinyin(IME_CODE_ADDR,IME_MODE_ADDR(count));
    case BIM_IME_WUBI:
        if(KB(IME_BOOT_ADDR(length))>4)return ~0u;
        return native_gui_ime_FindWubi(IME_CODE_ADDR,IME_MODE_ADDR(count));
    case BIM_IME_BIHUA:case BIM_IME_FUHAO:return native_gui_ime_FindBihua(IME_CODE_ADDR,IME_MODE_ADDR(count));
    default:return 0;
    }
}

FN(native_gui_ime_UpdateCharacterPage)
int native_gui_ime_UpdateCharacterPage(void)
{
    unsigned previous_count=KB(IME_MODE_ADDR(count)),mode=KW(IME_MODE_ADDR(mode));
    unsigned width=mode==BIM_IME_SHOUXIE?9:10,offset,count;
    unsigned action=KB(IME_PAINT_ADDR(action));
    if(action==1){
        KB(IME_PAINT_ADDR(action))=0;
        if(!KB(IME_MODE_ADDR(page)))return 1;
        --KB(IME_MODE_ADDR(page));count=width;
        offset=KW(IME_RECOGNITION_ADDR(match))+KB(IME_MODE_ADDR(page))*width*2u;
    }else if(action==2){
        KB(IME_PAINT_ADDR(action))=0;
        if((KB(IME_MODE_ADDR(page))+1u)*width>=KB(IME_MODE_ADDR(count)))return 1;
        ++KB(IME_MODE_ADDR(page));
        count=KB(IME_MODE_ADDR(count))-KB(IME_MODE_ADDR(page))*width;
        if(count>width)count=width;
        offset=KW(IME_RECOGNITION_ADDR(match))+KB(IME_MODE_ADDR(page))*width*2u;
    }else{
        unsigned char related=KB(IME_MODE_ADDR(alternate))==1?85:255;
        offset=native_gui_ime_FindCurrent(related);
        if(offset==~0u){
            if(KB(IME_BOOT_ADDR(length))){
                --KB(IME_BOOT_ADDR(length));KB(IME_CODE_ADDR+KB(IME_BOOT_ADDR(length)))=0;
                if(KW(IME_MODE_ADDR(mode))==BIM_IME_BIHUA)KH(IME_STROKES_ADDR+KB(IME_BOOT_ADDR(length))*2u)=0;
                if(KB(IME_BOOT_ADDR(length))){
                    unsigned found=native_gui_ime_FindCurrent(related);
                    if(found!=~0u)KW(IME_RECOGNITION_ADDR(match))=found;
                }else{KB(IME_MODE_ADDR(count))=(unsigned char)previous_count;return 1;}
            }else{
                KB(IME_CODE_ADDR)=0;
                if(KW(IME_MODE_ADDR(mode))==BIM_IME_BIHUA)KH(IME_STROKES_ADDR)=0;
                KB(IME_MODE_ADDR(count))=(unsigned char)previous_count;
            }
            return 1;
        }
        KW(IME_RECOGNITION_ADDR(match))=offset;KB(IME_MODE_ADDR(page))=0;
        count=KB(IME_MODE_ADDR(count));if(count>width)count=width;
    }
    native_gui_ime_CopyCharacters(offset,(unsigned char)count,IME_CANDIDATES_ADDR);
    return 1;
}

FN(native_gui_ime_TranslatePoint)
unsigned char native_gui_ime_TranslatePoint(unsigned short x,unsigned short y)
{
    unsigned mode=KW(IME_MODE_ADDR(mode)),index;
    if(mode==BIM_IME_SHOUXIE){
        if(point_in(x,y,IME_KEY(key_areas[3]))){
            index=(unsigned)(quotient(x-KI(IME_KEY(key_areas[3].left)),18)+quotient(y-KI(IME_KEY(key_areas[3].top)),18)*3);
            unsigned count=native_runtime_strlen(IME_CANDIDATES_ADDR)/2u;
            if(index>=count||!count)return 254;
            KH(IME_MODE_ADDR(selection))=KH(IME_CANDIDATES_ADDR+index*2u);return 255;
        }
        if(point_in(x,y,IME_KEY(key_areas[4])))return KB(IME_KEY(left)+(unsigned)quotient(y-KI(IME_KEY(key_areas[4].top)),14));
        if(point_in(x,y,IME_KEY(key_areas[5])))return KB(IME_KEY(right)+(unsigned)quotient(y-KI(IME_KEY(key_areas[5].top)),14));
        return 254;
    }
    if(mode==BIM_IME_QPSHOUXIE){
        if(x>=KI(IME_KEY(key_areas[0].left))&&x<native_runtime_strlen(IME_CANDIDATES_ADDR)/2u*16u&&
           y>=KI(IME_KEY(key_areas[0].top))&&y<=KI(IME_KEY(key_areas[0].bottom))){
            index=(unsigned)quotient(x-KI(IME_KEY(key_areas[0].left)),16);
            KH(IME_MODE_ADDR(selection))=KH(IME_CANDIDATES_ADDR+index*2u);return 255;
        }
        if(x>=KI(IME_KEY(key_areas[1].left))&&x<KI(IME_KEY(key_areas[1].right))&&y>=KI(IME_KEY(key_areas[1].top))&&y<=KI(IME_KEY(key_areas[1].bottom)))
            return KB(IME_KEY(command)+(unsigned)quotient(x-KI(IME_KEY(key_areas[1].left)),20));
        return 254;
    }
    if(mode==BIM_IME_SHUZI){
        index=(unsigned char)(quotient(x,40)+(y>>4)*4u);
        KB(IME_MODE_ADDR(code))=KB(IME_KEY(digits)+index);return 16;
    }
    if(mode==BIM_IME_ENGLISH){
        index=(unsigned char)((x>>4)+(y>>4)*10u);
        if(KB(IME_WINDOW_ADDR(lowercase))==1)KB(IME_MODE_ADDR(code))=KB(IME_KEY(lowercase)+index);
        else if(KB(IME_WINDOW_ADDR(lowercase))==0)KB(IME_MODE_ADDR(code))=KB(IME_KEY(uppercase)+index);
        return 1;
    }
    if(mode==BIM_IME_FUHAO){
        unsigned row=(y>>4)*12u;
        if((unsigned short)(x-2u)<=155u)index=(unsigned)quotient((int)x-2,13)+row;
        else if(x<=1)index=row;
        else index=row+11u;
        return (unsigned char)index;
    }
    if(y<=15){
        if(x<=15)return 252;
        if(x>=16&&x<=143)return 251;
        if(x>=144&&x<=159)return 253;
    }
    if((unsigned)(y-16u)<=15u)return 255;
    if(mode==BIM_IME_BIHUA){
        if(y<=63){
            index=(unsigned char)(x>>5);
            if(KB(IME_BOOT_ADDR(length))<=4){
                KH(IME_STROKES_ADDR+KB(IME_BOOT_ADDR(length))*2u)=KH(IME_KEY(strokes)+index*2u);
                KB(IME_CODE_ADDR+KB(IME_BOOT_ADDR(length)))=KB(IME_KEY(stroke_keys)+index);
                ++KB(IME_BOOT_ADDR(length));
            }
            return (unsigned char)index;
        }
        if(x<=63)return 5;
        if((unsigned)(x-64u)>63u)return 7;
        if(!KB(IME_BOOT_ADDR(length)))return 6;
        --KB(IME_BOOT_ADDR(length));KB(IME_CODE_ADDR+KB(IME_BOOT_ADDR(length)))=0;
        KH(IME_STROKES_ADDR+KB(IME_BOOT_ADDR(length))*2u)=0;return 254;
    }
    index=(unsigned char)((x>>4)+((y>>4)-2u)*10u);
    if(KB(IME_BOOT_ADDR(length))>6)return 0;
    unsigned char code=KB(IME_KEY(lowercase)+index);
    if(code==14){
        if(KB(IME_BOOT_ADDR(length))){
            KB(IME_CODE_ADDR+KB(IME_BOOT_ADDR(length))-1u)=0;--KB(IME_BOOT_ADDR(length));
        }else KB(IME_MODE_ADDR(code))=14;
        return 254;
    }
    if(code!=32&&code!=28&&code!=58){
        KB(IME_CODE_ADDR+KB(IME_BOOT_ADDR(length)))=code;++KB(IME_BOOT_ADDR(length));
    }
    KB(IME_MODE_ADDR(code))=code;return (unsigned char)KW(IME_MODE_ADDR(mode));
}
