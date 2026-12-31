/* Private C recovery: DC cache, private/compatible GC and clipping ownership. */
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "raster_pixel.h"
#undef FN
#include "dc_abi.h"
_Static_assert(offsetof(struct raster_gc,pixels)==68,"storage exchanged by compatible DC");
FN(native_gui_GetSysPixelIndex)
u32 native_gui_GetSysPixelIndex(unsigned index)
{ return index<sizeof(native_gui_system_pixels)/sizeof(*native_gui_system_pixels)?native_gui_system_pixels[index]:0xffffffffu; }
FN(native_gui_internal_ControlByKind)
u32 native_gui_internal_ControlByKind(u32 window)
{ return window && *(volatile short*)GUI_WINDOW_ADDR(window,kind)==DESKTOP_CONTROL_KIND?window:0; }
FN(native_gui_internal_WindowClipState)
volatile ClipState *native_gui_internal_WindowClipState(u32 window)
{ return window?(volatile ClipState*)GUI_WINDOW_WORD(window,visible_clip):&native_gui_screen_clip_state; }
/* SDK guiGdi.h capability numbers. Keep the order of the volatile reads. */
#ifndef GDCAP_COLORNUM
enum {
    GDCAP_COLORNUM=0, GDCAP_HPIXEL=1, GDCAP_VPIXEL=2, GDCAP_MAXX=3,
    GDCAP_MAXY=4, GDCAP_DEPTH=5, GDCAP_BPP=6
};
#endif
enum { CACHED_DC_COUNT=5 };
_Static_assert(GDCAP_COLORNUM==0 && GDCAP_HPIXEL==1 && GDCAP_VPIXEL==2 &&
               GDCAP_MAXX==3 && GDCAP_MAXY==4 && GDCAP_DEPTH==5 && GDCAP_BPP==6,
               "SDK display capability order");
_Static_assert(CACHED_DC_COUNT*sizeof(DC)==0x424,"DC cache byte count");

FN(native_gui_GetGDCapability)
int native_gui_GetGDCapability(volatile DC *dc,unsigned index)
{
    dc=screen_if_zero(dc);
    if(index>GDCAP_BPP)return -1;
    GALProperty method;
    if(index==GDCAP_COLORNUM)method=native_gui_gal_output->colors_fn;
    else if(index==GDCAP_HPIXEL || index==GDCAP_MAXX)method=native_gui_gal_output->width_fn;
    else if(index==GDCAP_VPIXEL || index==GDCAP_MAXY)method=native_gui_gal_output->height_fn;
    else if(index==GDCAP_DEPTH)return native_gui_gal_output->bits_fn((SDKGC *)dc->gc);
    else return native_gui_gal_output->bytes_fn((volatile GC *)dc->gc);
    int result=method((SDKGC *)dc->gc);
    return index==GDCAP_MAXX || index==GDCAP_MAXY?sub32(result,1):result;
}
FN(native_gui_internal_ResetDCCache)
void native_gui_internal_ResetDCCache(void)
{
    volatile u8 *p=(void *)native_gui_cached_dc;
    for(unsigned i=0;i<CACHED_DC_COUNT*sizeof(*native_gui_cached_dc);++i)p[i]=0;
}
FN(native_gui_internal_InitCachedRegions)
void native_gui_internal_InitCachedRegions(void)
{
    for(unsigned i=0;i<CACHED_DC_COUNT;++i){
        native_gui_InitClipRgn(&native_gui_cached_dc[i].logical,(BlockHeap*)&native_gui_clip_node_heap);
        native_gui_cached_dc[i].state=0;native_gui_cached_dc[i].version=0;
        native_gui_InitClipRgn(&native_gui_cached_dc[i].effective,(BlockHeap*)&native_gui_clip_node_heap);
    }
}
static __attribute__((noinline)) void defaults(volatile DC *dc,u32 window)
{
    dc->window=window;dc->gc=native_gui_gal_output->physical;
    D32(dc,BBK_DC_AT(background))=native_gui_GetSysPixelIndex(15);D32(dc,BBK_DC_AT(background_mode))=0;D32(dc,BBK_DC_AT(brush_type))=0;
    D32(dc,BBK_DC_AT(brush_colour))=native_gui_GetSysPixelIndex(15);D32(dc,BBK_DC_AT(field40))=0;D32(dc,BBK_DC_AT(field36))=0;D32(dc,BBK_DC_AT(pen_type))=0;
    D32(dc,BBK_DC_AT(pen_colour))=native_gui_GetSysPixelIndex(16);D32(dc,BBK_DC_AT(pen_x))=0;D32(dc,BBK_DC_AT(pen_y))=0;
    D32(dc,BBK_DC_AT(text_colour))=native_gui_GetSysPixelIndex(16);D32(dc,BBK_DC_AT(font))=(u32)&native_gui_font_system_logfont;D32(dc,BBK_DC_AT(tab_stop))=8;
    D32(dc,BBK_DC_AT(text_x))=0;D32(dc,BBK_DC_AT(text_y))=0;D32(dc,BBK_DC_AT(character_extra))=0;D32(dc,BBK_DC_AT(above_extra))=0;D32(dc,BBK_DC_AT(below_extra))=0;D32(dc,BBK_DC_AT(map_mode))=0;
    D32(dc,BBK_DC_AT(viewport_x))=0;D32(dc,BBK_DC_AT(viewport_y))=0;D32(dc,BBK_DC_AT(viewport_width))=1;D32(dc,BBK_DC_AT(viewport_height))=1;D32(dc,BBK_DC_AT(logical_x))=0;D32(dc,BBK_DC_AT(logical_y))=0;D32(dc,BBK_DC_AT(logical_width))=1;D32(dc,BBK_DC_AT(logical_height))=1;
}
static __attribute__((noinline)) void set_window_bounds(volatile DC *dc,unsigned client)
{
    volatile Rect *r=R64(dc);u32 window=dc->window;
    if(!window){bytes_copy(r,&native_gui_desktop_outer,16);return;}
    unsigned offset=client ? offsetof(struct NativeWindowFields,client) :
                             offsetof(struct NativeWindowFields,outer);
    r->left=(int)W32(window,offset+offsetof(struct NativeWindowBox,left));r->top=(int)W32(window,offset+offsetof(struct NativeWindowBox,top));
    r->right=(int)W32(window,offset+offsetof(struct NativeWindowBox,right));r->bottom=(int)W32(window,offset+offsetof(struct NativeWindowBox,bottom));
    u32 parent=GUI_WINDOW_WORD(window,parent);
    while(parent){
        r->left=add32(r->left,(int)GUI_WINDOW_WORD(parent,client.left));r->top=add32(r->top,(int)GUI_WINDOW_WORD(parent,client.top));
        r->right=add32(r->right,(int)GUI_WINDOW_WORD(parent,client.left));r->bottom=add32(r->bottom,(int)GUI_WINDOW_WORD(parent,client.top));
        parent=GUI_WINDOW_WORD(parent,parent);
    }
}
FN(native_gui_internal_ClipDCToParents)
void native_gui_internal_ClipDCToParents(volatile ClipRgn *region,u32 window)
{
    u32 owner=GUI_WINDOW_WORD(window,owner);int x=0,y=0;
    for(;;){
        Rect rect;
        rect.left=add32((int)GUI_WINDOW_WORD(owner,client.left),x);rect.top=add32((int)GUI_WINDOW_WORD(owner,client.top),y);
        rect.right=add32((int)GUI_WINDOW_WORD(owner,client.right),x);rect.bottom=add32((int)GUI_WINDOW_WORD(owner,client.bottom),y);
        native_gui_IntersectClipRect(region,&rect);
        if(owner==GUI_WINDOW_WORD(window,parent))break;
        x=add32(x,(int)GUI_WINDOW_WORD(owner,client.left));y=add32(y,(int)GUI_WINDOW_WORD(owner,client.top));
        u32 candidate=window;
        while(GUI_WINDOW_WORD(owner,first_child)!=GUI_WINDOW_WORD(GUI_WINDOW_WORD(candidate,parent),first_child))candidate=GUI_WINDOW_WORD(candidate,parent);
        owner=candidate;
    }
}
FN(native_gui_internal_InitializeWindowDC)
void native_gui_internal_InitializeWindowDC(volatile DC *dc,u32 window,unsigned client)
{
    defaults(dc,window);dc->state=native_gui_internal_WindowClipState(window);dc->version=dc->state->version;
    native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
    set_window_bounds(dc,client);D32(dc,BBK_DC_AT(client))=client;
    if(client)native_gui_IntersectClipRect(&dc->effective,R64(dc));
    u32 control=native_gui_internal_ControlByKind(dc->window);
    if(control && !(GUI_WINDOW_WORD(control,extra_style)&(unsigned)BBK_WS_EX_CTRLASMAINWIN))native_gui_internal_ClipDCToParents(&dc->effective,control);
}
FN(native_gui_internal_InitScreenDC)
void native_gui_internal_InitScreenDC(void)
{
    volatile DC *dc=&native_gui_screen_dc;
    dc->type=8;dc->flags=0x81;defaults(dc,0);D32(dc,BBK_DC_AT(client))=0;
    native_gui_InitClipRgn(&dc->logical,(BlockHeap*)&native_gui_clip_node_heap);
    native_gui_InitClipRgn(&dc->effective,(BlockHeap*)&native_gui_clip_node_heap);
    dc->state=0;dc->version=0;
    R64(dc)->left=0;R64(dc)->top=0;
    R64(dc)->right=sub32(native_gui_gal_output->width,1);R64(dc)->bottom=sub32(native_gui_gal_output->height,1);
    native_gui_SetClipRgn(&dc->logical,R64(dc));native_gui_SetClipRgn(&dc->effective,R64(dc));
}
FN(native_gui_internal_InitDCSystem)
int native_gui_internal_InitDCSystem(void)
{
    native_gui_internal_ResetDCCache();native_gui_InitBlockDataHeap(&native_gui_clip_node_heap,20,16);
    native_gui_internal_InitCachedRegions();native_gui_internal_InitScreenDC();return 1;
}
FN(native_gui_internal_DestroyDCSystem)
void native_gui_internal_DestroyDCSystem(void)
{ native_gui_DestroyBlockDataHeap(&native_gui_clip_node_heap); }
static __attribute__((noinline)) volatile DC *get_window_dc(u32 window,unsigned client)
{
    unsigned index=0;
    /* Preserve the original inclusive probe beyond the five initialized entries. */
    for(;index<=CACHED_DC_COUNT;++index){
        if(!native_gui_cached_dc[index].busy){
            native_gui_cached_dc[index].busy=1;native_gui_cached_dc[index].type=8;native_gui_cached_dc[index].flags=0x82;break;
        }
    }
    volatile DC *dc=&native_gui_cached_dc[index];
    native_gui_internal_InitializeWindowDC(dc,window,client);return dc;
}
FN(native_gui_GetClientDC)
volatile DC *native_gui_GetClientDC(u32 window){return get_window_dc(window,1);}
FN(native_gui_GetDC)
volatile DC *native_gui_GetDC(u32 window){return get_window_dc(window,0);}
FN(native_gui_ReleaseDC)
void native_gui_ReleaseDC(volatile DC *handle)
{
    volatile DC *dc=screen_if_zero(handle);native_gui_EmptyClipRgn(&dc->logical);
    if(GUI_WINDOW_WORD(dc->window,private_dc)==(u32)handle){
        dc->version=dc->state->version;native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
        if(D32(dc,BBK_DC_AT(client)))native_gui_IntersectClipRect(&dc->effective,R64(dc));
        u32 control=native_gui_internal_ControlByKind(dc->window);
        if(control && !(GUI_WINDOW_WORD(control,extra_style)&(unsigned)BBK_WS_EX_CTRLASMAINWIN))native_gui_internal_ClipDCToParents(&dc->effective,control);
    }else{
        dc->version=0;dc->state=0;native_gui_EmptyClipRgn(&dc->effective);dc->busy=0;
    }
}
static __attribute__((noinline)) void compatible_state(volatile DC *dc,volatile DC *source,u32 gc)
{
    bytes_copy(dc,source,sizeof(*dc));dc->type=8;dc->flags=0x83;dc->busy=1;dc->gc=gc;
    native_gui_InitClipRgn(&dc->logical,(BlockHeap*)&native_gui_clip_node_heap);
    native_gui_InitClipRgn(&dc->effective,(BlockHeap*)&native_gui_clip_node_heap);
    dc->state=0;dc->version=0;R64(dc)->left=0;R64(dc)->top=0;
    R64(dc)->right=add32(sub32(R64(source)->right,R64(source)->left),1);
    R64(dc)->bottom=add32(sub32(R64(source)->bottom,R64(source)->top),1);
    native_gui_SetClipRgn(&dc->effective,R64(dc));
}
FN(native_gui_CreateCompatibleDC)
volatile DC *native_gui_CreateCompatibleDC(volatile DC *handle)
{
    volatile DC *source=screen_if_zero(handle),*dc=(void*)native_runtime_malloc(sizeof(DC));if(!dc)return 0;
    int depth=native_gui_gal_output->bytes_fn((volatile GC*)source->gc);SDKGC *gc;
    int result=native_gui_gal_output->allocate((SDKGC*)source->gc,add32(sub32(R64(source)->right,R64(source)->left),1),
        add32(sub32(R64(source)->bottom,R64(source)->top),1),depth,&gc);
    if(result)return 0;
    compatible_state(dc,source,(u32)gc);return dc;
}
FN(native_gui_internal_CreateCompatibleDCWithBuffer)
volatile DC *native_gui_internal_CreateCompatibleDCWithBuffer(volatile DC *handle,int width,int height,int depth,u32 buffer,volatile u32 *previous)
{
    volatile DC *source=screen_if_zero(handle);Rect r={0,0,width,height};bytes_copy(R64(source),&r,sizeof(r));
    volatile DC *dc=(void*)native_runtime_malloc(sizeof(DC));if(!dc)return 0;
    SDKGC *gc;int result=native_gui_gal_output->allocate((SDKGC*)source->gc,width,height,depth,&gc);if(result)return 0;
    volatile GC *memory=(volatile GC *)gc;
    *previous=(u32)memory->pixels;
    memory->pixels=(volatile u8 *)buffer;
    compatible_state(dc,source,(u32)gc);
    return dc;
}
FN(native_gui_DeleteCompatibleDC)
void native_gui_DeleteCompatibleDC(volatile DC *handle)
{
    volatile DC *dc=screen_if_zero(handle);native_gui_gal_output->release((SDKGC*)dc->gc);
    native_gui_EmptyClipRgn(&dc->logical);native_gui_EmptyClipRgn(&dc->effective);native_runtime_free((u32)dc);
}
FN(native_gui_internal_DeleteCompatibleDCWithBuffer)
void native_gui_internal_DeleteCompatibleDCWithBuffer(volatile DC *handle,u32 previous)
{
    volatile DC *dc=screen_if_zero(handle);
    ((volatile GC *)dc->gc)->pixels=(volatile u8 *)previous;
    native_gui_gal_output->release((SDKGC*)dc->gc);native_gui_EmptyClipRgn(&dc->logical);native_gui_EmptyClipRgn(&dc->effective);native_runtime_free((u32)dc);
}
static __attribute__((noinline)) volatile DC *create_private(u32 window,unsigned client)
{
    volatile DC *dc=(void*)native_runtime_malloc(sizeof(DC));if(!dc)return 0;
    native_gui_InitClipRgn(&dc->logical,(BlockHeap*)&native_gui_clip_node_heap);
    native_gui_InitClipRgn(&dc->effective,(BlockHeap*)&native_gui_clip_node_heap);
    dc->busy=1;dc->type=8;dc->flags=0x82;native_gui_internal_InitializeWindowDC(dc,window,client);return dc;
}
FN(native_gui_CreatePrivateDC)
volatile DC *native_gui_CreatePrivateDC(u32 window){return create_private(window,0);}
FN(native_gui_CreatePrivateClientDC)
volatile DC *native_gui_CreatePrivateClientDC(u32 window){return create_private(window,1);}
FN(native_gui_DeletePrivateDC)
void native_gui_DeletePrivateDC(volatile DC *handle)
{ volatile DC *dc=screen_if_zero(handle);native_gui_EmptyClipRgn(&dc->logical);native_gui_EmptyClipRgn(&dc->effective);native_runtime_free((u32)dc); }
static __attribute__((noinline)) int mapped(volatile DC *dc,int value,unsigned origin,unsigned scale,unsigned divisor,unsigned viewport,unsigned offset)
{
    unsigned product=(unsigned)sub32(value,I32(dc,origin))*D32(dc,scale);
    unsigned quotient=native_runtime_map_divide(product,D32(dc,divisor));
    return add32(add32((int)quotient,I32(dc,offset)),I32(dc,viewport));
}
FN(native_gui_internal_RefreshDCClip)
int native_gui_internal_RefreshDCClip(volatile DC *dc,unsigned force)
{
    if(!force){
        if(dc->flags==0x82 && dc->window){
            u32 host=GUI_WINDOW_WORD(dc->window,owner);
            if(host && !(GUI_WINDOW_WORD(host,style)&(unsigned)BBK_WS_VISIBLE))return 0;
            if(!(GUI_WINDOW_WORD(dc->window,style)&(unsigned)BBK_WS_VISIBLE))return 0;
        }
        if(dc->version==dc->state->version)return 1;
    }
    native_gui_EmptyClipRgn(&dc->effective);
    volatile ClipNode *node=dc->logical.head;
    for(;node;node=node->next){
        Rect r;bytes_copy(&r,node,16);
        if(dc!=&native_gui_screen_dc){
            if(!D32(dc,BBK_DC_AT(map_mode))){r.left=add32(r.left,I32(dc,BBK_DC_AT(bounds.left)));r.top=add32(r.top,I32(dc,BBK_DC_AT(bounds.top)));}
            else{r.left=mapped(dc,r.left,BBK_DC_AT(logical_x),BBK_DC_AT(viewport_width),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));r.top=mapped(dc,r.top,BBK_DC_AT(logical_y),BBK_DC_AT(viewport_height),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));}
        }
        if(dc!=&native_gui_screen_dc){
            if(!D32(dc,BBK_DC_AT(map_mode))){r.right=add32(r.right,I32(dc,BBK_DC_AT(bounds.left)));r.bottom=add32(r.bottom,I32(dc,BBK_DC_AT(bounds.top)));}
            else{r.right=mapped(dc,r.right,BBK_DC_AT(logical_x),BBK_DC_AT(viewport_width),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));r.bottom=mapped(dc,r.bottom,BBK_DC_AT(logical_y),BBK_DC_AT(viewport_height),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));}
        }
        for(volatile ClipNode *screen=dc->state->region.head;screen;screen=screen->next){
            Rect screen_rect,intersection;bytes_copy(&screen_rect,screen,16);
            if(native_gui_IntersectRect(&intersection,&r,&screen_rect))native_gui_AddClipRect(&dc->effective,&intersection);
        }
    }
    if(!dc->logical.head)native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
    set_window_bounds(dc,D32(dc,BBK_DC_AT(client)));native_gui_IntersectClipRect(&dc->effective,R64(dc));
    u32 control=native_gui_internal_ControlByKind(dc->window);
    if(control && !(GUI_WINDOW_WORD(control,extra_style)&(unsigned)BBK_WS_EX_CTRLASMAINWIN))native_gui_internal_ClipDCToParents(&dc->effective,control);
    dc->version=dc->state->version;return 1;
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_gal_output")))
__typeof__(native_gui_gal_output) native_gui_gal_output;
_Static_assert(sizeof(native_gui_gal_output)==4,"native_gui_gal_output RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_system_pixels")))
__typeof__(native_gui_system_pixels) native_gui_system_pixels;
_Static_assert(sizeof(native_gui_system_pixels)==68,"native_gui_system_pixels RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_screen_clip_state")))
__typeof__(native_gui_screen_clip_state) native_gui_screen_clip_state;
_Static_assert(sizeof(native_gui_screen_clip_state)==32,"native_gui_screen_clip_state RAM extent");

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_screen_dc")))
__typeof__(native_gui_screen_dc) native_gui_screen_dc;
_Static_assert(sizeof(native_gui_screen_dc)==212,"native_gui_screen_dc RAM extent");

/* The DC system creates the 16-node clip allocator. The descriptor
 * immediately follows the 0x424-byte cache, not an extra DC record. */
__attribute__((used,aligned(4),section(".bss.native_gui_clip_node_heap")))
__typeof__(native_gui_clip_node_heap) native_gui_clip_node_heap;
_Static_assert(sizeof(native_gui_clip_node_heap)==16,"clip allocator bytes");
_Static_assert(0x2292adc+CACHED_DC_COUNT*sizeof(DC)==0x2292f00,"cache and allocator boundary");
