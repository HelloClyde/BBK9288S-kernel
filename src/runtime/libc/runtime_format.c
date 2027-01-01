/* SPDX-License-Identifier: Apache-2.0 */
#include "native_boot_state.h"
#include "runtime_format_abi.h"
#include "native_format_tables.h"

FORMAT_FN(native_format_emit_packet)
int native_format_emit_packet(unsigned descriptor,const char *source,int count)
{
    volatile unsigned char *packet=BOOT_OUTPUT.bytes;
    int original=count;
    (void)descriptor;
    while(count){
        int chunk=count>BBK_CONSOLE_CHUNK?BBK_CONSOLE_CHUNK:count;
        count-=chunk;
        packet[0]=(unsigned char)chunk;
        for(int i=1;i<=chunk;++i)packet[i]=(unsigned char)*source++;
    }
    return original;
}

FORMAT_FN(native_format_digit_character)
int native_format_digit_character(unsigned value)
{
    int character=(signed char)value;
    return (unsigned)(character-'0')<=9u?character:0;
}

/* C33's fixed compiler places the last named variadic parameter on the
 * caller stack. Both public forms therefore have exactly TWO named args. */
FORMAT_FN(native_runtime_sprintf)
int native_runtime_sprintf(char *destination,const char *format,...)
{
    va_list arguments;
    va_start(arguments,format);
    int count=native_format_core('M',destination,format,(const unsigned *)arguments);
    va_end(arguments);
    destination[count<0?0:count]=0;
    return count;
}

__attribute__((used,noinline))
int native_format_sprintf_words(unsigned destination,unsigned format,...)
{
    va_list arguments;
    va_start(arguments,format);
    int count=native_format_core('M',(char *)destination,(const char *)format,(const unsigned *)arguments);
    va_end(arguments);
    ((char *)destination)[count<0?0:count]=0;
    return count;
}

struct format_output { unsigned mode;char *cursor;void *original;int count; };
static int write_span(struct format_output *output,const char *source,int size)
{
    if(output->mode=='S'){
        unsigned descriptor=((const unsigned *)output->original)[1];
        if(native_format_emit_packet(descriptor,source,size)!=size)return 0;
    }else{
        format_copy(output->cursor,source,(unsigned)size);
        output->cursor+=size;
    }
    output->count+=size;
    return 1;
}
static int write_padding(struct format_output *output,int size,int zero)
{
    /* These are the native 20-byte ROM padding spans, including their
     * original <=20 final emission (also when the final count is zero). */
    const char *text=zero?BBK_FORMAT_PAD(zero_fill):BBK_FORMAT_PAD(blank_fill);
    while(size>BBK_FORMAT_PAD_RUN){
        if(!write_span(output,text,BBK_FORMAT_PAD_RUN))return 0;
        size-=BBK_FORMAT_PAD_RUN;
    }
    return write_span(output,text,size);
}

FORMAT_FN(native_format_core)
int native_format_core(unsigned mode,void *destination,const char *format,const unsigned *arguments)
{
    struct format_output output={mode,(char *)destination,destination,0};
    struct native_format_state state;
    char buffer[28];
    state.arguments=arguments;
    /* Default/unsupported conversions have zero text spans. Give their
     * zero-length source an actual object rather than form a pointer from
     * the original private stack residue. No bytes from this slot escape. */
    state.text=buffer;
    if(!format)return 0;
    while(format){
        const char *begin=format;
        while(*format && *format!='%')++format;
        if(!write_span(&output,begin,(int)(format-begin)))return -1;
        if(*format!='%')break;
        ++format;
        state.alignment=state.sign=state.zero=state.alternate='L';
        for(;;++format){
            if(*format=='-')state.alignment='H';
            else if(*format=='+')state.sign='+';
            else if(*format==' '){if(state.sign=='L')state.sign=' ';}
            else if(*format=='0')state.zero='H';
            else if(*format=='#')state.alternate='H';
            else break;
        }
        state.width=0;
        if(*format=='*'){
            state.width=(int)*state.arguments++;
            if(state.width<0){state.alignment='H';state.width=(int)(0u-(unsigned)state.width);}
            ++format;
        }else while(native_format_digit_character((unsigned char)*format))
            state.width=(int)((unsigned)state.width*10u+(unsigned char)*format++-'0');
        state.precision=-1;
        if(*format=='.'){
            ++format;state.precision=0;
            if(*format=='*'){state.precision=(int)*state.arguments++;++format;}
            else while(native_format_digit_character((unsigned char)*format))
                state.precision=(int)((unsigned)state.precision*10u+(unsigned char)*format++-'0');
        }
        state.length='L';
        if(*format=='h'||*format=='l')state.length=(unsigned char)*format++;
        format=native_format_conversion(&state,(char *)format,buffer);
        if(!write_padding(&output,state.leading_spaces,0)
           ||!write_span(&output,buffer,state.prefix_size)
           ||!write_padding(&output,state.leading_zeroes,1)
           ||!write_span(&output,state.text,state.first_size)
           ||!write_padding(&output,state.middle_zeroes,1)
           ||!write_span(&output,state.text+state.first_size,state.second_size)
           ||!write_padding(&output,state.trailing_zeroes,1)
           ||!write_padding(&output,state.trailing_spaces,0))return -1;
    }
    return output.count;
}

FORMAT_FN(native_format_conversion)
char *native_format_conversion(struct native_format_state *s,char *format,char *buffer)
{
    s->leading_spaces=s->prefix_size=s->leading_zeroes=s->first_size=0;
    s->middle_zeroes=s->second_size=s->trailing_zeroes=s->trailing_spaces=0;
    unsigned spec=(unsigned char)*format;
    if(spec=='c'){
        *buffer++=*(const unsigned char *)s->arguments++;
        s->text=buffer;s->prefix_size=1;
    }else if(spec=='s'){
        s->text=(char *)*s->arguments++;
        s->first_size=(int)format_length(s->text);
        if(s->precision>=0 && s->precision<s->first_size)s->first_size=s->precision;
    }else if(spec=='d'||spec=='i'){
        unsigned value=s->length=='h'?(unsigned)(int)*(const short *)s->arguments:(unsigned)*s->arguments;
        ++s->arguments;
        if((int)value<0){buffer[s->prefix_size++]='-';value=0u-value;}
        else if(s->sign==' '||s->sign=='+')buffer[s->prefix_size++]=(char)s->sign;
        s->text=buffer+s->prefix_size;
        native_format_integer(s,value,10,format);
    }else if(spec=='u'||spec=='o'||spec=='x'||spec=='X'){
        /* LD.H is signed even on this unsigned-conversion path. */
        unsigned value=s->length=='h'?(unsigned)(int)*(const short *)s->arguments:(unsigned)*s->arguments;
        ++s->arguments;
        if(s->alternate=='H' && spec!='u'){
            buffer[s->prefix_size++]='0';
            if(spec!='o')buffer[s->prefix_size++]=(char)spec;
        }
        s->text=buffer+s->prefix_size;
        native_format_integer(s,value,spec=='o'?8:spec=='u'?10:16,format);
    }else if(spec=='e'||spec=='E'||spec=='f'||spec=='g'||spec=='G'){
        unsigned low=s->arguments[0],high=s->arguments[1];s->arguments+=2;
        if((int)high<0){buffer[s->prefix_size++]='-';high&=0x7fffffffu;}
        else if(s->sign==' '||s->sign=='+')buffer[s->prefix_size++]=(char)s->sign;
        s->text=buffer+s->prefix_size;
        /* Original g/G rewrites the conversion byte before float formatting. */
        if(spec=='g')*(volatile unsigned char *)(unsigned)format='e';
        else if(spec=='G')*(volatile unsigned char *)(unsigned)format='E';
        if(s->precision<0)s->precision=6;
        native_format_float(s,low,high,format);
    }else if(spec=='%'){
        *buffer++='%';s->text=buffer;s->prefix_size=1;
    }else{
        *buffer=(char)spec;s->prefix_size=1;s->width=0;
    }
    s->width-=s->prefix_size+s->leading_zeroes+s->first_size+s->middle_zeroes+s->second_size+s->trailing_zeroes;
    if(s->width>0){if(s->alignment=='L')s->leading_spaces=s->width;else s->trailing_spaces=s->width;}
    return format+1;
}

FORMAT_FN(native_format_integer)
void native_format_integer(struct native_format_state *s,unsigned value,unsigned base,const char *format)
{
    char digits[24];int first=24;
    const char *alphabet=*format=='X'?"0123456789ABCDEF":"0123456789abcdef";
    do{digits[--first]=alphabet[value%base];value/=base;}while(value && first>0);
    s->first_size=24-first;format_copy(s->text,digits+first,(unsigned)s->first_size);
    if(s->precision>0){if(s->precision>s->first_size)s->leading_zeroes=s->precision-s->first_size;}
    else if(s->precision==0){if(*s->text=='0')s->first_size=0;}
    else if(s->zero=='H' && s->alignment=='L' && s->width>s->first_size+s->prefix_size)
        s->leading_zeroes=s->width-s->first_size-s->prefix_size;
}
