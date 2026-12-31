/* Private recovery of recursive invalidation and paired painting lifecycle. */
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "paint_abi.h"
#include "native_gui_caret.h"
#define CARET_WORD(base,field) W32((base),offsetof(NativeCaret,field))
_Static_assert(offsetof(NativeCaret,x)==0 && offsetof(NativeCaret,y)==4 &&
               offsetof(NativeCaret,inverted_pixels)==12 && offsetof(NativeCaret,full_width)==32 &&
               offsetof(NativeCaret,full_height)==36 && offsetof(NativeCaret,drawn)==44,
               "caret position, saved area and blink state");
static __attribute__((noinline)) void client_extent(u32 window,volatile Rect *r)
{
    r->left=0;r->top=0;r->right=sub32((int)GUI_WINDOW_WORD(window,client.right),(int)GUI_WINDOW_WORD(window,client.left));
    r->bottom=sub32((int)GUI_WINDOW_WORD(window,client.bottom),(int)GUI_WINDOW_WORD(window,client.top));
}
static __attribute__((noinline)) void subtract_origin(volatile Rect *r,const volatile Rect *source,u32 window,unsigned offset)
{
    r->left=sub32(source->left,(int)W32(window,offset+offsetof(struct NativeWindowBox,left)));r->top=sub32(source->top,(int)W32(window,offset+offsetof(struct NativeWindowBox,top)));
    r->right=sub32(source->right,(int)W32(window,offset+offsetof(struct NativeWindowBox,left)));r->bottom=sub32(source->bottom,(int)W32(window,offset+offsetof(struct NativeWindowBox,top)));
}
FN(native_gui_ClientToScreen)
void native_gui_ClientToScreen(u32 window,volatile int *x,volatile int *y)
{
    if(!window || TAG(window)!=DESKTOP_WINDOW_TAG)return;
    do{*x=add32(*x,(int)GUI_WINDOW_WORD(window,client.left));*y=add32(*y,(int)GUI_WINDOW_WORD(window,client.top));window=GUI_WINDOW_WORD(window,parent);}while(window);
}
FN(native_gui_internal_PropagateInvalidation)
void native_gui_internal_PropagateInvalidation(u32 window,const volatile Rect *input,const volatile Rect *full)
{
    if(KIND(window)!=0x11 && KIND(window)!=0x12)return;
    volatile ClipRgn *region=INVALID(window);if(GUI_WINDOW_WORD(window,paint_depth))return;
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
    for(;window;window=GUI_WINDOW_WORD(window,link.control.next)){
        if(!(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE))continue;
        Rect client,outer,translated,intersection;client_extent(window,&client);
        if(input){
            outer.left=0;outer.top=0;outer.right=sub32((int)GUI_WINDOW_WORD(window,outer.right),(int)GUI_WINDOW_WORD(window,outer.left));
            outer.bottom=sub32((int)GUI_WINDOW_WORD(window,outer.bottom),(int)GUI_WINDOW_WORD(window,outer.top));
            subtract_origin(&translated,input,window,offsetof(struct NativeWindowFields,outer));
            if(native_gui_IntersectRect(&intersection,&translated,&outer))native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,(u32)&intersection);
            subtract_origin(&translated,input,window,offsetof(struct NativeWindowFields,client));
            if(native_gui_IntersectRect(&intersection,&translated,&client)){
                native_gui_internal_PropagateInvalidation(window,&intersection,&client);
                native_gui_SendMessage(window,BBK_MSG_ERASEBKGND,0,(u32)&intersection);
            }
            u32 child=GUI_WINDOW_WORD(window,first_child);
            if(child)native_gui_internal_InvalidateDescendants(child,&translated,erase);
        }else{
            native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);
            native_gui_internal_PropagateInvalidation(window,0,&client);
            native_gui_SendMessage(window,BBK_MSG_ERASEBKGND,0,0);
            u32 child=GUI_WINDOW_WORD(window,first_child);
            if(child)native_gui_internal_InvalidateDescendants(child,0,erase);
        }
    }
}
FN(native_gui_internal_InvalidateRect)
int native_gui_internal_InvalidateRect(u32 window,const volatile Rect *input,unsigned erase)
{
    Rect full,requested,intersection;int kind=KIND(window);
    if(kind==DESKTOP_MAIN_KIND){
        client_extent(window,&full);volatile ClipRgn *region=INVALID(window);
        if(GUI_WINDOW_WORD(window,paint_depth))return 0;
        if(input){
            bytes_copy(&requested,input,16);native_gui_NormalizeRect(&requested);
            if(native_gui_IsCovered(&full,&requested))native_gui_SetClipRgn(region,&full);
            else if(native_gui_IntersectRect(&intersection,&requested,&full))native_gui_AddClipRect(region,&intersection);
        }else{native_gui_SetClipRgn(region,&full);bytes_copy(&requested,&full,16);}
        if(erase){
            native_gui_ClientToScreen(window,&requested.left,&requested.top);
            native_gui_ClientToScreen(window,&requested.right,&requested.bottom);
            native_gui_SendMessage(window,BBK_MSG_ERASEBKGND,0,(u32)&requested);
        }
    }else if(kind==DESKTOP_CONTROL_KIND){
        client_extent(window,&full);
        if(erase){
            if(input){
                if(native_gui_IntersectRect(&intersection,input,&full))native_gui_SendMessage(window,BBK_MSG_ERASEBKGND,0,(u32)&intersection);
            }else native_gui_SendMessage(window,BBK_MSG_ERASEBKGND,0,0);
        }
        native_gui_internal_PropagateInvalidation(window,input,&full);
    }else return 0;
    u32 child=GUI_WINDOW_WORD(window,first_child);if(child)native_gui_internal_InvalidateDescendants(child,input,erase);
    return 1;
}
FN(native_gui_InvalidateRect)
int native_gui_InvalidateRect(u32 window,const volatile Rect *rect,unsigned erase)
{ int result=native_gui_internal_InvalidateRect(window,rect,erase);native_gui_PostMessage(window,BBK_MSG_PAINT,0,0);return result; }
FN(native_gui_SetMapMode)
void native_gui_SetMapMode(volatile DC *dc,int mode){if(dc)D32(dc,BBK_DC_AT(map_mode))=(u32)mode;}
FN(native_gui_SetInstantPaint)
void native_gui_SetInstantPaint(unsigned paint)
{ native_gui_fb_shadow_enabled=paint;if(!paint && native_gui_display_backend_active)native_gui_MemToScreen(0,0,0,0); }
FN(native_gui_internal_PrepareCaret)
void native_gui_internal_PrepareCaret(u32 caret)
{
    int x=(int)CARET_WORD(caret,x),y=(int)CARET_WORD(caret,y);
    native_gui_ClientToScreen(CARET_WORD(caret,owner),&x,&y);
    native_gui_SaveScreenBox(x,y,(int)CARET_WORD(caret,full_width),(int)CARET_WORD(caret,full_height),CARET_WORD(caret,saved_pixels));
    u32 bitmap=CARET_WORD(caret,bitmap);
    if(bitmap){
        volatile u8 *source=(void*)CARET_WORD(caret,saved_pixels),
                    *destination=(void*)CARET_WORD(caret,inverted_pixels),
                    *pixels=(void*)W32(bitmap,offsetof(T_GUI_Bitmap,vpBits));
        for(int i=0;i<(int)CARET_WORD(caret,image_bytes);i=add32(i,1))destination[i]=source[i]^pixels[i];
    }else{
        volatile u8 *source=(void*)CARET_WORD(caret,saved_pixels),
                    *destination=(void*)CARET_WORD(caret,inverted_pixels);unsigned mask=255;
        if(native_gui_gal_output->bytes==1){
            unsigned bits=(unsigned)native_gui_gal_output->bits;if(bits>8)return;
            mask=(~(255u<<(bits&31)))&255;
        }
        for(int i=0;i<(int)CARET_WORD(caret,image_bytes);i=add32(i,1))destination[i]=source[i]^mask;
    }
}
FN(native_gui_BeginPaint)
volatile DC *native_gui_BeginPaint(u32 window)
{
    if(TAG(window)!=DESKTOP_WINDOW_TAG)return 0;
    volatile DC *dc=native_gui_GetClientDC(window);GUI_WINDOW_WORD(window,paint_depth)=GUI_WINDOW_WORD(window,paint_depth)+1;
    u32 caret=GUI_WINDOW_WORD(window,auxiliary.caret);
    if(caret && CARET_WORD(caret,visible)){
        if(CARET_WORD(caret,drawn))native_gui_SetInstantPaint(1);
        caret=GUI_WINDOW_WORD(window,auxiliary.caret);
        native_gui_PutSavedBoxOnDC(dc,(int)CARET_WORD(caret,x),(int)CARET_WORD(caret,y),(int)CARET_WORD(caret,full_width),(int)CARET_WORD(caret,full_height),CARET_WORD(caret,saved_pixels));
        native_gui_SetInstantPaint(0);
    }
    native_gui_SelectClipRegion(dc,INVALID(window));return dc;
}
FN(native_gui_EndPaint)
void native_gui_EndPaint(u32 window,volatile DC *dc)
{
    int tag=TAG(window);if(tag!=DESKTOP_WINDOW_TAG)return;
    native_gui_EmptyClipRgn(INVALID(window));GUI_WINDOW_WORD(window,paint_depth)=GUI_WINDOW_WORD(window,paint_depth)-1;
    u32 caret=GUI_WINDOW_WORD(window,auxiliary.caret);
    if(caret && CARET_WORD(caret,visible) && CARET_WORD(caret,drawn)){
        native_gui_SetMapMode(dc,0);native_gui_SelectClipRect(dc,0);
        native_gui_internal_PrepareCaret(GUI_WINDOW_WORD(window,auxiliary.caret));native_gui_SetInstantPaint((unsigned)tag);
        caret=GUI_WINDOW_WORD(window,auxiliary.caret);
        native_gui_PutSavedBoxOnDC(dc,(int)CARET_WORD(caret,x),(int)CARET_WORD(caret,y),(int)CARET_WORD(caret,full_width),(int)CARET_WORD(caret,full_height),CARET_WORD(caret,inverted_pixels));
        native_gui_SetInstantPaint(0);
    }
    native_gui_ReleaseDC(dc);
}

__attribute__((used,aligned(4),section(".bss.native_gui_display_backend_active")))
__typeof__(native_gui_display_backend_active) native_gui_display_backend_active;
_Static_assert(sizeof(native_gui_display_backend_active)==4,"native_gui_display_backend_active RAM extent");
