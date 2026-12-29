/* Public GAL transfers retain the original clipping and coordinate policy. */
#include "native_gui_encoded_image.h"
#include "gui_gal_driver_completion.h"
static int plus(int a,int b){return(int)((u32)a+(u32)b);}
static int minus(int a,int b){return(int)((u32)a-(u32)b);}
static int last(int a,int count){return minus(plus(a,count),1);}
static int pixel_bytes(int bpp){int n=plus(bpp,7);if(n<0)n=plus(bpp,14);return n>>3;}
FN(native_gui_gal_GetPalette)
int native_gui_gal_GetPalette(SDKGC *handle,int first,int count,GCColor *colors)
{volatile GC *gc=(volatile GC*)handle;gc->get_palette(handle,first,count,colors);return 0;}
FN(native_gui_gal_SetPalette)
int native_gui_gal_SetPalette(SDKGC *handle,int first,int count,GCColor *colors)
{volatile GC *gc=(volatile GC*)handle;gc->set_palette(handle,first,count,colors);return 0;}
FN(native_gui_gal_GetBox)
int native_gui_gal_GetBox(SDKGC *handle,int x,int y,int width,int height,void *buffer)
{
    volatile GC *gc=(volatile GC*)handle;int bytes=pixel_bytes(gc->bpp);
    int pitch=(int)((u32)width*(u32)bytes);volatile u8 *out=buffer;
    if(width<=0||height<=0||last(x,width)<0||x>=gc->width||last(y,height)<0||y>=gc->height)return -1;
    if(y<0){height=plus(height,y);out-=y*pitch;y=0;}
    if(x<0){width=plus(width,x);out-=x*bytes;x=0;}
    if(last(y,height)>gc->height)height=plus(minus(gc->height,y),1);
    if(last(x,width)>gc->width)width=plus(minus(gc->width,x),1);
    gc->get_box(handle,x,y,width,height,(void*)out,pitch);return 0;
}
FN(native_gui_gal_PutHLine)
int native_gui_gal_PutHLine(SDKGC *handle,int x,int y,int width,void *buffer)
{
    volatile GC *gc=(volatile GC*)handle;int bytes=pixel_bytes(gc->bpp);volatile u8 *input=buffer;
    if(width<=0||!gc->clipping)return -1;
    if(last(x,width)<gc->min_x||x>gc->max_x||y<gc->min_y||y>gc->max_y)return -1;
    if(x<gc->min_x){int amount=minus(gc->min_x,x);input+=amount*bytes;width=minus(width,amount);x=gc->min_x;}
    /* This horizontal callback has the native exclusive right-edge quirk. */
    if(last(x,width)>gc->max_x)width=minus(gc->max_x,x);
    gc->put_hline(handle,x,y,width,(void*)input);return 0;
}
FN(native_gui_gal_GetHLine)
int native_gui_gal_GetHLine(SDKGC *handle,int x,int y,int width,void *buffer)
{(void)handle;(void)x;(void)y;(void)width;(void)buffer;return -1;}
FN(native_gui_gal_PutVLine)
int native_gui_gal_PutVLine(SDKGC *handle,int x,int y,int height,void *buffer)
{
    volatile GC *gc=(volatile GC*)handle;int bytes=pixel_bytes(gc->bpp);volatile u8 *input=buffer;
    if(height<=0||!gc->clipping)return -1;
    if(last(y,height)<gc->min_y||y>gc->max_y||x<gc->min_x||x>gc->max_x)return -1;
    if(y<gc->min_y){int amount=minus(gc->min_y,y);input+=amount*bytes;height=minus(height,amount);y=gc->min_y;}
    if(last(y,height)>gc->max_y)height=plus(minus(gc->max_y,y),1);
    gc->put_vline(handle,x,y,height,(void*)input);return 0;
}
FN(native_gui_gal_GetVLine)
int native_gui_gal_GetVLine(SDKGC *handle,int x,int y,int height,void *buffer)
{(void)handle;(void)x;(void)y;(void)height;(void)buffer;return -1;}

/* Shared clipping has distinct callers: a full encoded image uses the
 * requested width as source pitch; the subimage reads width16 at header+8. */
static int image_area(SDKGC *handle,int x,int y,int width,int height,u8 *image,int picture_x,int picture_y,int picture_width)
{
    volatile GC *gc=(volatile GC*)handle;
    if(width<=0||height<=0)return -1;
    if(gc->clipping){
        if(last(x,width)<gc->min_x||x>gc->max_x||last(y,height)<gc->min_y||y>gc->max_y)return -1;
        if(y<gc->min_y){height=minus(height,minus(gc->min_y,y));y=gc->min_y;}
        if(x<gc->min_x){width=minus(width,minus(gc->min_x,x));x=gc->min_x;}
        if(last(y,height)>gc->max_y)height=plus(minus(gc->max_y,y),1);
        if(last(x,width)>gc->max_x)width=plus(minus(gc->max_x,x),1);
    }else{
        if(last(x,width)<0||x>=gc->width||last(y,height)<0||y>=gc->height)return -1;
        if(y<0){height=plus(height,y);image-=y*picture_width;y=0;}
        if(x<0){width=plus(width,x);x=0;}
        if(last(y,height)>=gc->height)height=minus(gc->height,y);
        if(last(x,width)>=gc->width)width=minus(gc->width,x);
    }
    /* Fixed payload displacement even when dataoffset differs. */
    return gc->put_image_area(handle,(unsigned)x,(unsigned)y,(unsigned)width,(unsigned)height,image+sizeof(BMP_HEADER),picture_x,picture_y,picture_width),0;
}
FN(native_gui_gal_PutImageArea)
int native_gui_gal_PutImageArea(SDKGC *handle,int x,int y,int width,int height,u8 *image)
{volatile GC *gc=(volatile GC*)handle;int pitch=(int)((u32)width*(u32)pixel_bytes(gc->bpp));return image_area(handle,x,y,width,height,image,x,y,pitch);}
FN(native_gui_gal_PutSubImageArea)
int native_gui_gal_PutSubImageArea(SDKGC *handle,int x,int y,int width,int height,u8 *image,int delta_x,int delta_y)
{
    volatile GC *gc=(volatile GC*)handle;
    /* The subimage path reads two individual little-endian bytes. */
    unsigned picture_width=(unsigned)image[GUI_BMP_OFFSET(width)] |
                           ((unsigned)image[GUI_BMP_OFFSET(width)+1]<<8);
    int pitch=(int)((u32)picture_width*(u32)pixel_bytes(gc->bpp));
    return image_area(handle,x,y,width,height,image,minus(x,delta_x),minus(y,delta_y),pitch);
}
