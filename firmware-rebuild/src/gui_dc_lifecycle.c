/* Private C recovery: DC cache, private/compatible GC and clipping ownership. */
#include "dc_abi.h"
FN(native_gui_GetSysPixelIndex)
u32 native_gui_GetSysPixelIndex(unsigned index)
{ return index<=16?native_gui_system_pixels[index]:0xffffffffu; }
FN(native_gui_internal_ControlByKind)
u32 native_gui_internal_ControlByKind(u32 window)
{ return window && *(volatile short*)(window+2)==0x12?window:0; }
FN(native_gui_internal_WindowClipState)
volatile ClipState *native_gui_internal_WindowClipState(u32 window)
{ return window?(volatile ClipState*)W32(window,96):&native_gui_screen_clip_state; }
FN(native_gui_GetGDCapability)
int native_gui_GetGDCapability(volatile DC *dc,unsigned index)
{
    dc=screen_if_zero(dc);if(index>6)return -1;
    GALProperty method;
    if(index==0)method=native_gui_gal_output->colors_fn;
    else if(index==1 || index==3)method=native_gui_gal_output->width_fn;
    else if(index==2 || index==4)method=native_gui_gal_output->height_fn;
    else if(index==5)return native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)dc->gc);
    else return native_gui_gal_output->bytes_fn((volatile struct raster_gc*)dc->gc);
    int result=method((struct T_GAL_GraphicContext*)dc->gc);
    return index==3 || index==4?sub32(result,1):result;
}
FN(native_gui_internal_ResetDCCache)
void native_gui_internal_ResetDCCache(void)
{ volatile u8 *p=(void*)native_gui_cached_dc;for(unsigned i=0;i<0x424;++i)p[i]=0; }
FN(native_gui_internal_InitCachedRegions)
void native_gui_internal_InitCachedRegions(void)
{
    for(unsigned i=0;i<=4;++i){
        native_gui_InitClipRgn(&native_gui_cached_dc[i].logical,(BlockHeap*)&native_gui_clip_node_heap);
        native_gui_cached_dc[i].state=0;native_gui_cached_dc[i].version=0;
        native_gui_InitClipRgn(&native_gui_cached_dc[i].effective,(BlockHeap*)&native_gui_clip_node_heap);
    }
}
static __attribute__((noinline)) void defaults(volatile DC *dc,u32 window)
{
    dc->window=window;dc->gc=native_gui_gal_output->physical;
    D32(dc,20)=native_gui_GetSysPixelIndex(15);D32(dc,24)=0;D32(dc,28)=0;
    D32(dc,32)=native_gui_GetSysPixelIndex(15);D32(dc,40)=0;D32(dc,36)=0;D32(dc,44)=0;
    D32(dc,48)=native_gui_GetSysPixelIndex(16);D32(dc,52)=0;D32(dc,56)=0;
    D32(dc,80)=native_gui_GetSysPixelIndex(16);D32(dc,84)=(u32)native_gui_default_font;D32(dc,88)=8;
    D32(dc,92)=0;D32(dc,96)=0;D32(dc,100)=0;D32(dc,104)=0;D32(dc,108)=0;D32(dc,112)=0;
    D32(dc,116)=0;D32(dc,120)=0;D32(dc,124)=1;D32(dc,128)=1;D32(dc,132)=0;D32(dc,136)=0;D32(dc,140)=1;D32(dc,144)=1;
}
static __attribute__((noinline)) void set_window_bounds(volatile DC *dc,unsigned client)
{
    volatile Rect *r=R64(dc);u32 window=dc->window;
    if(!window){bytes_copy(r,&native_gui_desktop_outer,16);return;}
    unsigned offset=client?20:4;
    r->left=(int)W32(window,offset);r->top=(int)W32(window,offset+4);
    r->right=(int)W32(window,offset+8);r->bottom=(int)W32(window,offset+12);
    u32 parent=W32(window,188);
    while(parent){
        r->left=add32(r->left,(int)W32(parent,20));r->top=add32(r->top,(int)W32(parent,24));
        r->right=add32(r->right,(int)W32(parent,20));r->bottom=add32(r->bottom,(int)W32(parent,24));
        parent=W32(parent,188);
    }
}
FN(native_gui_internal_ClipDCToParents)
void native_gui_internal_ClipDCToParents(volatile ClipRgn *region,u32 window)
{
    u32 owner=W32(window,184);int x=0,y=0;
    for(;;){
        Rect rect;
        rect.left=add32((int)W32(owner,20),x);rect.top=add32((int)W32(owner,24),y);
        rect.right=add32((int)W32(owner,28),x);rect.bottom=add32((int)W32(owner,32),y);
        native_gui_IntersectClipRect(region,&rect);
        if(owner==W32(window,188))break;
        x=add32(x,(int)W32(owner,20));y=add32(y,(int)W32(owner,24));
        u32 candidate=window;
        while(W32(owner,192)!=W32(W32(candidate,188),192))candidate=W32(candidate,188);
        owner=candidate;
    }
}
FN(native_gui_internal_InitializeWindowDC)
void native_gui_internal_InitializeWindowDC(volatile DC *dc,u32 window,unsigned client)
{
    defaults(dc,window);dc->state=native_gui_internal_WindowClipState(window);dc->version=dc->state->version;
    native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
    set_window_bounds(dc,client);D32(dc,60)=client;
    if(client)native_gui_IntersectClipRect(&dc->effective,R64(dc));
    u32 control=native_gui_internal_ControlByKind(dc->window);
    if(control && !(W32(control,40)&0x40000000u))native_gui_internal_ClipDCToParents(&dc->effective,control);
}
FN(native_gui_internal_InitScreenDC)
void native_gui_internal_InitScreenDC(void)
{
    volatile DC *dc=&native_gui_screen_dc;
    dc->type=8;dc->flags=0x81;defaults(dc,0);D32(dc,60)=0;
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
    for(;index<=5;++index){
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
    if(W32(dc->window,60)==(u32)handle){
        dc->version=dc->state->version;native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
        if(D32(dc,60))native_gui_IntersectClipRect(&dc->effective,R64(dc));
        u32 control=native_gui_internal_ControlByKind(dc->window);
        if(control && !(W32(control,40)&0x40000000u))native_gui_internal_ClipDCToParents(&dc->effective,control);
    }else{
        dc->version=0;dc->state=0;native_gui_EmptyClipRgn(&dc->effective);dc->busy=0;
    }
}
static __attribute__((noinline)) void compatible_state(volatile DC *dc,volatile DC *source,u32 gc)
{
    bytes_copy(dc,source,212);dc->type=8;dc->flags=0x83;dc->busy=1;dc->gc=gc;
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
    volatile DC *source=screen_if_zero(handle),*dc=(void*)native_runtime_malloc(212);if(!dc)return 0;
    int depth=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)source->gc);struct T_GAL_GraphicContext *gc;
    int result=native_gui_gal_output->allocate((struct T_GAL_GraphicContext*)source->gc,add32(sub32(R64(source)->right,R64(source)->left),1),
        add32(sub32(R64(source)->bottom,R64(source)->top),1),depth,&gc);
    if(result)return 0;
    compatible_state(dc,source,(u32)gc);return dc;
}
FN(native_gui_internal_CreateCompatibleDCWithBuffer)
volatile DC *native_gui_internal_CreateCompatibleDCWithBuffer(volatile DC *handle,int width,int height,int depth,u32 buffer,volatile u32 *previous)
{
    volatile DC *source=screen_if_zero(handle);Rect r={0,0,width,height};bytes_copy(R64(source),&r,16);
    volatile DC *dc=(void*)native_runtime_malloc(212);if(!dc)return 0;
    struct T_GAL_GraphicContext *gc;int result=native_gui_gal_output->allocate((struct T_GAL_GraphicContext*)source->gc,width,height,depth,&gc);if(result)return 0;
    *previous=W32(gc,68);W32(gc,68)=buffer;compatible_state(dc,source,(u32)gc);return dc;
}
FN(native_gui_DeleteCompatibleDC)
void native_gui_DeleteCompatibleDC(volatile DC *handle)
{
    volatile DC *dc=screen_if_zero(handle);native_gui_gal_output->release((struct T_GAL_GraphicContext*)dc->gc);
    native_gui_EmptyClipRgn(&dc->logical);native_gui_EmptyClipRgn(&dc->effective);native_runtime_free((u32)dc);
}
FN(native_gui_internal_DeleteCompatibleDCWithBuffer)
void native_gui_internal_DeleteCompatibleDCWithBuffer(volatile DC *handle,u32 previous)
{
    volatile DC *dc=screen_if_zero(handle);W32(dc->gc,68)=previous;
    native_gui_gal_output->release((struct T_GAL_GraphicContext*)dc->gc);native_gui_EmptyClipRgn(&dc->logical);native_gui_EmptyClipRgn(&dc->effective);native_runtime_free((u32)dc);
}
static __attribute__((noinline)) volatile DC *create_private(u32 window,unsigned client)
{
    volatile DC *dc=(void*)native_runtime_malloc(212);if(!dc)return 0;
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
            u32 host=W32(dc->window,184);
            if(host && !(W32(host,36)&0x08000000u))return 0;
            if(!(W32(dc->window,36)&0x08000000u))return 0;
        }
        if(dc->version==dc->state->version)return 1;
    }
    native_gui_EmptyClipRgn(&dc->effective);
    volatile ClipNode *node=dc->logical.head;
    for(;node;node=node->next){
        Rect r;bytes_copy(&r,node,16);
        if(dc!=&native_gui_screen_dc){
            if(!D32(dc,112)){r.left=add32(r.left,I32(dc,64));r.top=add32(r.top,I32(dc,68));}
            else{r.left=mapped(dc,r.left,132,124,140,116,64);r.top=mapped(dc,r.top,136,128,144,120,68);}
        }
        if(dc!=&native_gui_screen_dc){
            if(!D32(dc,112)){r.right=add32(r.right,I32(dc,64));r.bottom=add32(r.bottom,I32(dc,68));}
            else{r.right=mapped(dc,r.right,132,124,140,116,64);r.bottom=mapped(dc,r.bottom,136,128,144,120,68);}
        }
        for(volatile ClipNode *screen=dc->state->region.head;screen;screen=screen->next){
            Rect screen_rect,intersection;bytes_copy(&screen_rect,screen,16);
            if(native_gui_IntersectRect(&intersection,&r,&screen_rect))native_gui_AddClipRect(&dc->effective,&intersection);
        }
    }
    if(!dc->logical.head)native_gui_ClipRgnCopy(&dc->effective,&dc->state->region);
    set_window_bounds(dc,D32(dc,60));native_gui_IntersectClipRect(&dc->effective,R64(dc));
    u32 control=native_gui_internal_ControlByKind(dc->window);
    if(control && !(W32(control,40)&0x40000000u))native_gui_internal_ClipDCToParents(&dc->effective,control);
    dc->version=dc->state->version;return 1;
}
