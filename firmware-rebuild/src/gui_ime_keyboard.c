/* SPDX-License-Identifier: Apache-2.0 - IME hit regions and composition pages.
 * Unvalidated ordinary C draft. Original invalid-mode paths used uninitialized
 * saved values. Unsupported modes use a defined ten-cell page in this C view;
 * ordinary comparisons are restricted to the original supported IME modes. */
#include "native_gui_ime.h"
#include "native_runtime_integer.h"
unsigned native_runtime_strlen(unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define KW(a) (*(volatile unsigned*)(a))
#define KI(a) (*(volatile int*)(a))
#define KB(a) (*(volatile unsigned char*)(a))
#define KH(a) (*(volatile unsigned short*)(a))
static int quotient(int value,int divisor)
{return(int)native_runtime_map_divide((unsigned)value,(unsigned)divisor);}
static int point_in(int x,int y,unsigned rectangle)
{return x>=KI(rectangle)&&x<=KI(rectangle+8u)&&y>=KI(rectangle+4u)&&y<=KI(rectangle+12u);}

FN(native_gui_ime_AdjustY)
int native_gui_ime_AdjustY(unsigned unused,unsigned short *y)
{
    (void)unused;unsigned origin,maximum;
    switch(KW(0x22a4264u)){
    case 2:case 4:case 8:origin=140;maximum=78;break;
    case 1:case 16:case 32:origin=172;maximum=46;break;
    case 64:origin=164;maximum=54;break;
    case 128:origin=184;maximum=34;break;
    default:return -1;
    }
    unsigned short local=(unsigned short)(*y-origin);
    if(local>maximum)return -1;*y=local;return 0;
}

FN(native_gui_ime_FindCurrent)
unsigned native_gui_ime_FindCurrent(unsigned char related)
{
    if(related==85)return native_gui_ime_FindRelated(KH(0x22a4270u),0x22a426du);
    switch(KW(0x22a4264u)){
    case 0:case 1:return 1;
    case 2:return native_gui_ime_FindPinyin(0x22a425cu,0x22a426du);
    case 4:
        if(KB(0x2380740u)>4)return ~0u;
        return native_gui_ime_FindWubi(0x22a425cu,0x22a426du);
    case 8:case 32:return native_gui_ime_FindBihua(0x22a425cu,0x22a426du);
    default:return 0;
    }
}

FN(native_gui_ime_UpdateCharacterPage)
int native_gui_ime_UpdateCharacterPage(void)
{
    unsigned previous_count=KB(0x22a426du),mode=KW(0x22a4264u);
    unsigned width=mode==64?9:10,offset,count;
    unsigned action=KB(0x22a4275u);
    if(action==1){
        KB(0x22a4275u)=0;
        if(!KB(0x22a426cu))return 1;
        --KB(0x22a426cu);count=width;
        offset=KW(0x22a4234u)+KB(0x22a426cu)*width*2u;
    }else if(action==2){
        KB(0x22a4275u)=0;
        if((KB(0x22a426cu)+1u)*width>=KB(0x22a426du))return 1;
        ++KB(0x22a426cu);
        count=KB(0x22a426du)-KB(0x22a426cu)*width;
        if(count>width)count=width;
        offset=KW(0x22a4234u)+KB(0x22a426cu)*width*2u;
    }else{
        unsigned char related=KB(0x22a426eu)==1?85:255;
        offset=native_gui_ime_FindCurrent(related);
        if(offset==~0u){
            if(KB(0x2380740u)){
                --KB(0x2380740u);KB(0x22a425cu+KB(0x2380740u))=0;
                if(KW(0x22a4264u)==8)KH(0x22a4250u+KB(0x2380740u)*2u)=0;
                if(KB(0x2380740u)){
                    unsigned found=native_gui_ime_FindCurrent(related);
                    if(found!=~0u)KW(0x22a4234u)=found;
                }else{KB(0x22a426du)=(unsigned char)previous_count;return 1;}
            }else{
                KB(0x22a425cu)=0;
                if(KW(0x22a4264u)==8)KH(0x22a4250u)=0;
                KB(0x22a426du)=(unsigned char)previous_count;
            }
            return 1;
        }
        KW(0x22a4234u)=offset;KB(0x22a426cu)=0;
        count=KB(0x22a426du);if(count>width)count=width;
    }
    native_gui_ime_CopyCharacters(offset,(unsigned char)count,0x22a4238u);
    return 1;
}

FN(native_gui_ime_TranslatePoint)
unsigned char native_gui_ime_TranslatePoint(unsigned short x,unsigned short y)
{
    unsigned mode=KW(0x22a4264u),index;
    if(mode==64){
        if(point_in(x,y,0x21cd5a4u)){
            index=(unsigned)(quotient(x-KI(0x21cd5a4u),18)+quotient(y-KI(0x21cd5a8u),18)*3);
            unsigned count=native_runtime_strlen(0x22a4238u)/2u;
            if(index>=count||!count)return 254;
            KH(0x22a4270u)=KH(0x22a4238u+index*2u);return 255;
        }
        if(point_in(x,y,0x21cd5b4u))return KB(0x21cd5e4u+(unsigned)quotient(y-KI(0x21cd5b8u),14));
        if(point_in(x,y,0x21cd5c4u))return KB(0x21cd5e8u+(unsigned)quotient(y-KI(0x21cd5c8u),14));
        return 254;
    }
    if(mode==128){
        if(x>=KI(0x21cd574u)&&x<native_runtime_strlen(0x22a4238u)/2u*16u&&
           y>=KI(0x21cd578u)&&y<=KI(0x21cd580u)){
            index=(unsigned)quotient(x-KI(0x21cd574u),16);
            KH(0x22a4270u)=KH(0x22a4238u+index*2u);return 255;
        }
        if(x>=KI(0x21cd584u)&&x<KI(0x21cd58cu)&&y>=KI(0x21cd588u)&&y<=KI(0x21cd590u))
            return KB(0x21cd5ecu+(unsigned)quotient(x-KI(0x21cd584u),20));
        return 254;
    }
    if(mode==16){
        index=(unsigned char)(quotient(x,40)+(y>>4)*4u);
        KB(0x22a4272u)=KB(0x21cd658u+index);return 16;
    }
    if(mode==1){
        index=(unsigned char)((x>>4)+(y>>4)*10u);
        if(KB(0x22a4280u)==1)KB(0x22a4272u)=KB(0x21cd62cu+index);
        else if(KB(0x22a4280u)==0)KB(0x22a4272u)=KB(0x21cd600u+index);
        return 1;
    }
    if(mode==32){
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
    if(mode==8){
        if(y<=63){
            index=(unsigned char)(x>>5);
            if(KB(0x2380740u)<=4){
                KH(0x22a4250u+KB(0x2380740u)*2u)=KH(0x21cd5f4u+index*2u);
                KB(0x22a425cu+KB(0x2380740u))=KB(0x21cd668u+index);
                ++KB(0x2380740u);
            }
            return (unsigned char)index;
        }
        if(x<=63)return 5;
        if((unsigned)(x-64u)>63u)return 7;
        if(!KB(0x2380740u))return 6;
        --KB(0x2380740u);KB(0x22a425cu+KB(0x2380740u))=0;
        KH(0x22a4250u+KB(0x2380740u)*2u)=0;return 254;
    }
    index=(unsigned char)((x>>4)+((y>>4)-2u)*10u);
    if(KB(0x2380740u)>6)return 0;
    unsigned char code=KB(0x21cd62cu+index);
    if(code==14){
        if(KB(0x2380740u)){
            KB(0x22a425cu+KB(0x2380740u)-1u)=0;--KB(0x2380740u);
        }else KB(0x22a4272u)=14;
        return 254;
    }
    if(code!=32&&code!=28&&code!=58){
        KB(0x22a425cu+KB(0x2380740u))=code;++KB(0x2380740u);
    }
    KB(0x22a4272u)=code;return (unsigned char)KW(0x22a4264u);
}
