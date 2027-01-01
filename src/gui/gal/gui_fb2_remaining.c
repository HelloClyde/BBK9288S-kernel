/* Remaining physical packed two-bit transfer methods. */
#include "native_gui_rom_views.h"
#include "native_clock_display.h"
#include "gui_gal_driver_completion.h"

/* The GC PutHLine input is LSB-first packed data. It is not the separate
 * MSB-aligned BlitRow operation used by the image-area path. */
FN(native_gui_packed2_ReadBits)
unsigned native_gui_packed2_ReadBits(const volatile u8 *source,volatile u8 *phase,volatile unsigned short *index,unsigned count)
{
    unsigned at=*index,shift=*phase;count=(u8)count;
    unsigned first=source[at],next=source[at+1];
    unsigned value=(u8)((first>>(shift&31u))|(next<<((8u-shift)&31u)));
    value=(u8)(value<<((8u-count)&31u));value>>=(8u-count)&31u;
    unsigned advanced=(u8)(*phase+count);*phase=(u8)advanced;
    if(advanced>7){*phase=(u8)(advanced-8);*index=(unsigned short)(*index+1);}
    return value;
}
FN(native_gui_packed2_WritePackedRow)
void native_gui_packed2_WritePackedRow(volatile u8 *pixels,int x,int y,int width,const volatile u8 *source,unsigned source_phase)
{
    x=(short)x;y=(short)y;width=(short)width;
    if(width<=0)return;
    unsigned linear=(unsigned)y*native_gui_fb_read_width+(unsigned)x;
    unsigned short destination_index=(unsigned short)(linear>>2),index=0;
    unsigned phase=(linear&3u)*2u,first_pixels=4u-(linear&3u),padding=255;
    if(first_pixels>(unsigned)width){padding=(u8)(first_pixels-width);first_pixels=(u8)width;}
    unsigned bits=(u8)(first_pixels*2u);volatile u8 shift=(u8)source_phase;
    volatile u8 *destination=pixels+destination_index;
    if(bits==8&&!shift){
        bits=(unsigned short)(width*2);
        while(bits>7){*destination++=source[index];index=(unsigned short)(index+1);bits=(unsigned short)(bits-8);}
        if(!bits)return;
        destination_index=(unsigned short)(destination_index+index);shift=0;
    }else{
        unsigned value=(u8)(native_gui_packed2_ReadBits(source,&shift,&index,bits)<<(8u-bits));
        if(padding!=255)value=(u8)(value>>(padding*2u));
        unsigned old=*destination;
        for(unsigned n=phase;n<phase+bits;++n)old=(u8)(old&~(1u<<n));
        *destination++=(u8)(old|value);destination_index=(unsigned short)(destination_index+1);
        if(first_pixels==(unsigned)width)return;
        bits=(unsigned short)((width-first_pixels)*2);
        while(bits>7){*destination++=(u8)native_gui_packed2_ReadBits(source,&shift,&index,8);destination_index=(unsigned short)(destination_index+1);bits=(unsigned short)(bits-8);}
        if(!bits)return;
    }
    unsigned value=native_gui_packed2_ReadBits(source,&shift,&index,bits);
    destination=pixels+destination_index;
    unsigned old=*destination;old=(u8)((old>>bits)<<bits);*destination=(u8)(old|value);
}

FN(native_gui_packed2_ReadPackedRow)
void native_gui_packed2_ReadPackedRow(const volatile u8 *pixels,int x,int y,int width,volatile u8 *output)
{
    x=(short)x;y=(short)y;width=(short)width;
    /* The physical display is 160 pixels wide. Reject row lengths that
     * cannot fit the native 64-byte work area; no undefined C stack access
     * is used for the native zero/over-capacity path. */
    if(width<=0||width>251)return;
    unsigned linear=(unsigned)y*native_gui_fb_read_width+(unsigned)x;
    unsigned shift=(linear&3u)*2u;
    unsigned input=(unsigned)(width/4+2),count=(unsigned)(width+3)/4u;
    volatile u8 packed[64];for(unsigned i=0;i<64;++i)packed[i]=0;
    native_gui_hw_CopyBytes(pixels+(linear>>2),packed,input,0x77000000u);
    if(shift){
        /* Only bytes submitted by the second DMA are needed. The native
         * loop also touches inactive tail bytes whose prior values are not
         * defined; initialize them and avoid reading past this C object. */
        for(unsigned i=0;i<count;++i)
            packed[i]=(u8)((packed[i]>>shift)|(packed[i+1]<<(8u-shift)));
        packed[count-1]&=GUI_PACKED_TAIL_MASKS[2u*((unsigned)width&3u)];
    }
    native_gui_hw_CopyBytes(packed,output,count,0x77000000u);
}

FN(native_gui_packed2_PutImageArea)
void native_gui_packed2_PutImageArea(volatile u8 *pixels,int x,int y,int width,int height,const volatile u8 *image,int picture_x,int picture_y,int picture_width)
{
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;
    picture_x=(short)picture_x;picture_y=(short)picture_y;picture_width=(short)picture_width;
    if(x<picture_x||y<picture_y)return;
    int available=picture_x+picture_width-x;if(width>available)width=(short)available;
    int pitch=(picture_width+3)>>2;
    int dx=x-picture_x;
    const volatile u8 *row=image+(y-picture_y)*pitch+(dx>>2);
    unsigned shift=(u8)(2*(dx%4));
    int end=y+height;
    for(unsigned at=(unsigned short)y;(int)at<end;at=(unsigned short)(at+1)){
        native_gui_packed2_BlitRow(pixels,x,(short)at,width,row,shift);row+=pitch;
    }
}

FN(native_gui_fb2_PutHLine)
void native_gui_fb2_PutHLine(SDKGC *handle,int x,int y,int width,void *input)
{
    volatile GC *gc=(volatile GC*)handle;
    if(native_gui_fb_shadow_enabled)native_gui_packed2_WritePackedRow(native_gui_fb_shadow_pixels,x,y,width,input,0);
    native_gui_packed2_WritePackedRow(gc->pixels,x,y,width,input,0);
}
FN(native_gui_fb2_GetHLine)
void native_gui_fb2_GetHLine(SDKGC *handle,int x,int y,int width,void *output)
{volatile GC *gc=(volatile GC*)handle;native_gui_packed2_ReadPackedRow(gc->pixels,x,y,width,output);}
FN(native_gui_fb2_PutVLine)
void native_gui_fb2_PutVLine(SDKGC *handle,int x,int y,int height,void *input)
{
    volatile GC *gc=(volatile GC*)handle;const volatile u8 *source=input;
    for(int n=0;n<height;++n){
        unsigned color=source[n]&3u;
        if(native_gui_fb_shadow_enabled){
            unsigned offset=(unsigned)(y+n)*(unsigned)gc->pitch+(unsigned)(x>>2);
            volatile u8 *pixel=native_gui_fb_shadow_pixels+offset;
            unsigned shift=(u8)(3-(x%4));
            *pixel=(u8)((*pixel&bbk_packed_pixel_mask(shift))|(color<<((shift*2u)&31u)));
        }
        unsigned offset=(unsigned)(y+n)*(unsigned)gc->pitch+(unsigned)(x>>2);
        volatile u8 *pixel=gc->pixels+offset;
        unsigned shift=(u8)(3-(x%4));
        *pixel=(u8)((*pixel&bbk_packed_pixel_mask(shift))|(color<<((shift*2u)&31u)));
    }
}
FN(native_gui_fb2_GetVLine)
void native_gui_fb2_GetVLine(SDKGC *handle,int x,int y,int height,void *output)
{
    volatile GC *gc=(volatile GC*)handle;volatile u8 *out=output;
    for(int n=0;n<height;++n){
        volatile u8 value=0;native_gui_packed2_read_pixel(gc->pixels,x,y+n,&value);out[n]=value;
    }
}
FN(native_gui_fb2_GetBox)
void native_gui_fb2_GetBox(SDKGC *handle,int x,int y,int width,int height,void *output,int pitch)
{volatile GC *gc=(volatile GC*)handle;native_gui_packed2_GetBox(gc->pixels,x,y,width,height,output,pitch);}
FN(native_gui_fb2_PutImageArea)
int native_gui_fb2_PutImageArea(SDKGC *handle,unsigned x,unsigned y,unsigned width,unsigned height,u8 *input,int picture_x,int picture_y,int picture_width)
{
    volatile GC *gc=(volatile GC*)handle;
    if(native_gui_fb_shadow_enabled)native_gui_packed2_PutImageArea(native_gui_fb_shadow_pixels,(int)x,(int)y,(int)width,(int)height,input,picture_x,picture_y,picture_width);
    native_gui_packed2_PutImageArea(gc->pixels,(int)x,(int)y,(int)width,(int)height,input,picture_x,picture_y,picture_width);return 0;
}
