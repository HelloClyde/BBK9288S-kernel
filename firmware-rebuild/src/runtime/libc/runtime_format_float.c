/* SPDX-License-Identifier: Apache-2.0 */
#include "runtime_format_abi.h"

FORMAT_FN(native_format_decimal)
int native_format_decimal(sf_u64 value,int *exponent,int requested,char *digits)
{
    if(!native_soft_double_compare_wrapper_1(value,0)){digits[0]='0';return 1;}
    if(!requested)return 0;
    int count=0;
    do{
        int integer=native_soft_double_to_int(value);
        digits[count++]=(char)(integer+'0');
        value=native_soft_double_mul(native_soft_double_sub(value,native_soft_int_to_double(integer)),0x4024000000000000ULL);
    }while(count<requested+1);
    int last=count-1;
    if(requested-1-*exponent<=15 && *exponent+1<=15 && last>15)last=15;
    if((signed char)digits[last]>'4'){
        while(last){
            digits[last--]='0';++digits[last];
            if((signed char)digits[last]<='9')return last+1;
        }
        digits[0]='1';++*exponent;return 1;
    }
    digits[last--]='0';
    while((signed char)digits[last]=='0')--last;
    return last+1;
}

FORMAT_FN(native_format_float)
void native_format_float(struct native_format_state *s,unsigned low,unsigned high,const char *format)
{
    sf_u64 value=((sf_u64)high<<32)|low;
    if(high==0x7ff00000u && !low){format_copy(s->text,"Inf",3);s->first_size=3;s->zero='L';return;}
    if(high>0x7fefffffu){format_copy(s->text,"NaN",3);s->first_size=3;s->prefix_size=0;s->zero='L';return;}
    /* Literal powers, not executable ROM payload. Their binary64 values are
     * exactly the original ten-word decimal normalization data table. */
    static const sf_u64 powers[]={0x75154fdd7f73bf3cULL,0x5a827748f9301d32ULL,0x4d384f03e93ff9f5ULL,0x4693b8b5b5056e17ULL,0x4341c37937e08000ULL,0x4197d78400000000ULL,0x40c3880000000000ULL,0x4059000000000000ULL,0x4024000000000000ULL,0x3ff0000000000000ULL};
    static const int exponents[]={256,128,64,32,16,8,4,2,1,0};
    int exponent=0;
    if(native_soft_double_compare_wrapper_3(value,0x4024000000000000ULL)>=0){
        for(unsigned i=0;exponents[i]>0;++i)
            if(native_soft_double_compare_wrapper_3(value,powers[i])>=0){value=native_soft_double_div(value,powers[i]);exponent+=exponents[i];}
    }else if(native_soft_double_compare_wrapper_2(value,0)>0 && native_soft_double_compare_wrapper_4(value,0x3ff0000000000000ULL)<0){
        sf_u64 limit=(*format=='e'||*format=='E')?0x4024000000000000ULL:0x3ff0000000000000ULL;
        for(unsigned i=0;exponents[i]>0;++i)
            if(native_soft_double_compare_wrapper_4(native_soft_double_mul(value,powers[i]),limit)<0){value=native_soft_double_mul(value,powers[i]);exponent-=exponents[i];}
    }
    char digits[18];int requested,count,used;
    if(*format=='e'||*format=='E'){
        requested=s->precision<=16?s->precision+1:17;
        count=native_format_decimal(value,&exponent,requested,digits);
        s->text[0]=digits[0];used=1;
        if(count>1 || s->alternate=='H' || s->precision>0){
            s->text[1]='.';format_copy(s->text+2,digits+1,(unsigned)(count-1));used=count+1;
        }
        s->first_size=used;
        if(s->precision>count-1)s->middle_zeroes=s->precision+1-count;
        s->text[used++]=*format;
        s->text[used++]=exponent<0?'-':'+';
        unsigned absolute=exponent<0?(unsigned)-exponent:(unsigned)exponent;
        if(absolute>9){
            char text[10];int first=10;
            do{text[--first]=(char)(absolute%10+'0');absolute/=10;}while(absolute);
            format_copy(s->text+used,text+first,(unsigned)(10-first));s->second_size=12-first;
        }else{
            s->text[used]='0';s->text[used+1]=(char)(absolute+'0');s->second_size=4;
        }
    }else if(exponent<0){
        requested=s->precision>~exponent?s->precision+1+exponent:0;
        if(requested>17)requested=17;
        count=native_format_decimal(value,&exponent,requested,digits);
        s->text[0]='0';used=1;
        if(count>0 || s->alternate=='H' || s->precision>0){
            s->text[1]='.';used=2;format_copy(s->text+2,digits,(unsigned)count);
        }
        s->first_size=used;s->second_size=count;
        s->middle_zeroes=s->precision<~exponent?s->precision:~exponent;
        if(s->precision>s->second_size+s->middle_zeroes)s->trailing_zeroes=s->precision-s->second_size-s->middle_zeroes;
    }else{
        requested=s->precision<16-exponent?s->precision+1+exponent:17;
        count=native_format_decimal(value,&exponent,requested,digits);
        if(count>exponent+1){
            format_copy(s->text,digits,(unsigned)(exponent+1));s->text[exponent+1]='.';
            format_copy(s->text+exponent+2,digits+exponent+1,(unsigned)(count-exponent-1));
            s->first_size=exponent+1;s->second_size=count-exponent;
            if(s->precision>count-exponent-1)s->trailing_zeroes=s->precision-count+exponent+1;
        }else{
            format_copy(s->text,digits,(unsigned)count);s->first_size=count;
            if(s->alternate=='H' || s->precision>0){s->text[count]='.';s->second_size=1;s->trailing_zeroes=s->precision;}
            if(exponent+1>count)s->middle_zeroes=exponent-count+1;
        }
    }
    if(s->zero=='H' && s->alignment=='L'){
        int size=s->prefix_size+s->first_size+s->middle_zeroes+s->second_size+s->trailing_zeroes;
        if(s->width>size)s->leading_zeroes=s->width-size;
    }
}
