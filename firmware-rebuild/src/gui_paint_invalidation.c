/* Private recovery of recursive invalidation and paired painting lifecycle. */
#include "paint_abi.h"
static __attribute__((noinline)) void client_extent(u32 window,volatile Rect *r)
{
    r->left=0;r->top=0;r->right=sub32((int)W32(window,28),(int)W32(window,20));
    r->bottom=sub32((int)W32(window,32),(int)W32(window,24));
}
static __attribute__((noinline)) void subtract_origin(volatile Rect *r,const volatile Rect *source,u32 window,unsigned offset)
{
    r->left=sub32(source->left,(int)W32(window,offset));r->top=sub32(source->top,(int)W32(window,offset+4));
    r->right=sub32(source->right,(int)W32(window,offset));r->bottom=sub32(source->bottom,(int)W32(window,offset+4));
}
FN(native_gui_ClientToScreen)
void native_gui_ClientToScreen(u32 window,volatile int *x,volatile int *y)
{
    if(!window || TAG(window)!=1)return;
    do{*x=add32(*x,(int)W32(window,20));*y=add32(*y,(int)W32(window,24));window=W32(window,188);}while(window);
}
FN(native_gui_internal_PropagateInvalidation)
void native_gui_internal_PropagateInvalidation(u32 window,const volatile Rect *input,const volatile Rect *full)
{
    if(KIND(window)!=0x11 && KIND(window)!=0x12)return;
    volatile ClipRgn *region=INVALID(window);if(W32(window,92))return;
    if(input){
        Rect rect,intersection;bytes_copy(&rect,input,16);native_gui_NormalizeRect(&rect);
        if(!native_gui_IsCovered(full,&rect)){
            if(native_gui_IntersectRect(&intersection,&rect,full))native_gui_AddClipRect(region,&intersection);
            return;
        }
    }
    native_gui_SetClipRgn(region,full);
}
FN(native_gui_internal_InvalidateDescendants)
void native_gui_internal_InvalidateDescendants(u32 window,const volatile Rect *input,unsigned erase)
{
    for(;window;window=W32(window,208)){
        if(!(W32(window,36)&0x08000000u))continue;
        Rect client,outer,translated,intersection;client_extent(window,&client);
        if(input){
            outer.left=0;outer.top=0;outer.right=sub32((int)W32(window,12),(int)W32(window,4));
            outer.bottom=sub32((int)W32(window,16),(int)W32(window,8));
            subtract_origin(&translated,input,window,4);
            if(native_gui_IntersectRect(&intersection,&translated,&outer))native_gui_SendMessage(window,0xb2,0,(u32)&intersection);
            subtract_origin(&translated,input,window,20);
            if(native_gui_IntersectRect(&intersection,&translated,&client)){
                native_gui_internal_PropagateInvalidation(window,&intersection,&client);
                native_gui_SendMessage(window,0xb0,0,(u32)&intersection);
            }
            u32 child=W32(window,192);
            if(child)native_gui_internal_InvalidateDescendants(child,&translated,erase);
        }else{
            native_gui_SendMessage(window,0xb2,0,0);
            native_gui_internal_PropagateInvalidation(window,0,&client);
            native_gui_SendMessage(window,0xb0,0,0);
            u32 child=W32(window,192);
            if(child)native_gui_internal_InvalidateDescendants(child,0,erase);
        }
    }
}
FN(native_gui_internal_InvalidateRect)
int native_gui_internal_InvalidateRect(u32 window,const volatile Rect *input,unsigned erase)
{
    Rect full,requested,intersection;int kind=KIND(window);
    if(kind==0x11){
        client_extent(window,&full);volatile ClipRgn *region=INVALID(window);
        if(W32(window,92))return 0;
        if(input){
            bytes_copy(&requested,input,16);native_gui_NormalizeRect(&requested);
            if(native_gui_IsCovered(&full,&requested))native_gui_SetClipRgn(region,&full);
            else if(native_gui_IntersectRect(&intersection,&requested,&full))native_gui_AddClipRect(region,&intersection);
        }else{native_gui_SetClipRgn(region,&full);bytes_copy(&requested,&full,16);}
        if(erase){
            native_gui_ClientToScreen(window,&requested.left,&requested.top);
            native_gui_ClientToScreen(window,&requested.right,&requested.bottom);
            native_gui_SendMessage(window,0xb0,0,(u32)&requested);
        }
    }else if(kind==0x12){
        client_extent(window,&full);
        if(erase){
            if(input){
                if(native_gui_IntersectRect(&intersection,input,&full))native_gui_SendMessage(window,0xb0,0,(u32)&intersection);
            }else native_gui_SendMessage(window,0xb0,0,0);
        }
        native_gui_internal_PropagateInvalidation(window,input,&full);
    }else return 0;
    u32 child=W32(window,192);if(child)native_gui_internal_InvalidateDescendants(child,input,erase);
    return 1;
}
FN(native_gui_InvalidateRect)
int native_gui_InvalidateRect(u32 window,const volatile Rect *rect,unsigned erase)
{ int result=native_gui_internal_InvalidateRect(window,rect,erase);native_gui_PostMessage(window,0xb1,0,0);return result; }
FN(native_gui_SetMapMode)
void native_gui_SetMapMode(volatile DC *dc,int mode){if(dc)D32(dc,112)=(u32)mode;}
FN(native_gui_SetInstantPaint)
void native_gui_SetInstantPaint(unsigned paint)
{ native_gui_instant_paint=paint;if(!paint && native_gui_display_backend_active)native_gui_MemToScreen(0,0,0,0); }
FN(native_gui_internal_PrepareCaret)
void native_gui_internal_PrepareCaret(u32 caret)
{
    int x=(int)W32(caret,0),y=(int)W32(caret,4);native_gui_ClientToScreen(W32(caret,48),&x,&y);
    native_gui_SaveScreenBox(x,y,(int)W32(caret,32),(int)W32(caret,36),W32(caret,8));
    u32 bitmap=W32(caret,16);
    if(bitmap){
        volatile u8 *source=(void*)W32(caret,8),*destination=(void*)W32(caret,12),*pixels=(void*)W32(bitmap,20);
        for(int i=0;i<(int)W32(caret,28);i=add32(i,1))destination[i]=source[i]^pixels[i];
    }else{
        volatile u8 *source=(void*)W32(caret,8),*destination=(void*)W32(caret,12);unsigned mask=255;
        if(native_gui_gal_output->bytes==1){
            unsigned bits=(unsigned)native_gui_gal_output->bits;if(bits>8)return;
            mask=(~(255u<<(bits&31)))&255;
        }
        for(int i=0;i<(int)W32(caret,28);i=add32(i,1))destination[i]=source[i]^mask;
    }
}
FN(native_gui_BeginPaint)
volatile DC *native_gui_BeginPaint(u32 window)
{
    if(TAG(window)!=1)return 0;
    volatile DC *dc=native_gui_GetClientDC(window);W32(window,92)=W32(window,92)+1;
    u32 caret=W32(window,104);
    if(caret && W32(caret,40)){
        if(W32(caret,44))native_gui_SetInstantPaint(1);
        caret=W32(window,104);
        native_gui_PutSavedBoxOnDC(dc,(int)W32(caret,0),(int)W32(caret,4),(int)W32(caret,32),(int)W32(caret,36),W32(caret,8));
        native_gui_SetInstantPaint(0);
    }
    native_gui_SelectClipRegion(dc,INVALID(window));return dc;
}
FN(native_gui_EndPaint)
void native_gui_EndPaint(u32 window,volatile DC *dc)
{
    int tag=TAG(window);if(tag!=1)return;
    native_gui_EmptyClipRgn(INVALID(window));W32(window,92)=W32(window,92)-1;
    u32 caret=W32(window,104);
    if(caret && W32(caret,40) && W32(caret,44)){
        native_gui_SetMapMode(dc,0);native_gui_SelectClipRect(dc,0);
        native_gui_internal_PrepareCaret(W32(window,104));native_gui_SetInstantPaint((unsigned)tag);
        caret=W32(window,104);
        native_gui_PutSavedBoxOnDC(dc,(int)W32(caret,0),(int)W32(caret,4),(int)W32(caret,32),(int)W32(caret,36),W32(caret,12));
        native_gui_SetInstantPaint(0);
    }
    native_gui_ReleaseDC(dc);
}
