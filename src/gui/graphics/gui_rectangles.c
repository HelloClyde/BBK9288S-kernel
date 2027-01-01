/* Private draft: complete factory rectangle algebra, no business assembly. */
#include "clip_abi.h"
FN(native_gui_SetRect)
void native_gui_SetRect(volatile Rect *r,int l,int t,int right,int b)
{ r->left=l;r->top=t;r->right=right;r->bottom=b; }
FN(native_gui_SetRectEmpty)
void native_gui_SetRectEmpty(volatile Rect *r)
{ volatile u8 *p=(void*)r;for(unsigned i=0;i<16;++i)p[i]=0; }
FN(native_gui_CopyRect)
void native_gui_CopyRect(volatile Rect *d,const volatile Rect *s)
{ bytes_copy(d,s,16); }
FN(native_gui_IsRectEmpty)
int native_gui_IsRectEmpty(const volatile Rect *r)
{ return r->left==r->right || r->top==r->bottom; }
FN(native_gui_EqualRect)
int native_gui_EqualRect(const volatile Rect *a,const volatile Rect *b)
{ return a->left==b->left && a->right==b->right && a->top==b->top && a->bottom==b->bottom; }
FN(native_gui_NormalizeRect)
void native_gui_NormalizeRect(volatile Rect *r)
{
    int a=r->left,b=r->right;if(a>b){r->left=b;r->right=a;}
    a=r->top;b=r->bottom;if(a>b){r->top=b;r->bottom=a;}
}
FN(native_gui_IsCovered)
int native_gui_IsCovered(const volatile Rect *a,const volatile Rect *b)
{ return a->left>=b->left && a->top>=b->top && a->right<=b->right && a->bottom<=b->bottom; }
FN(native_gui_IntersectRect)
int native_gui_IntersectRect(volatile Rect *d,const volatile Rect *a,const volatile Rect *b)
{
    d->left=max(b->left,a->left);d->top=max(b->top,a->top);
    d->right=min(b->right,a->right);
    int bottom=min(b->bottom,a->bottom);d->bottom=bottom;
    if(d->left>d->right)return 0;
    return d->top<=bottom;
}
FN(native_gui_DoesIntersect)
int native_gui_DoesIntersect(const volatile Rect *a,const volatile Rect *b)
{
    int l=max(b->left,a->left),t=max(b->top,a->top),r=min(b->right,a->right),bottom=min(b->bottom,a->bottom);
    return l<=r && t<=bottom;
}
FN(native_gui_UnionRect)
int native_gui_UnionRect(volatile Rect *d,const volatile Rect *a,const volatile Rect *b)
{
    Rect x,y;bytes_copy(&x,a,16);bytes_copy(&y,b,16);
    native_gui_NormalizeRect(&x);native_gui_NormalizeRect(&y);
    if(x.left==y.left && x.right==y.right){
        if((x.top<=y.top && y.top>x.bottom && x.top<y.top) || y.bottom<x.top)return 0;
        d->left=x.left;d->right=x.right;d->top=min(x.top,y.top);d->bottom=max(x.bottom,y.bottom);return 1;
    }
    if(x.top!=y.top || x.bottom!=y.bottom)return 0;
    if((x.left<=y.left && y.left>x.right && x.left<y.left) || y.right<x.left)return 0;
    d->top=x.top;d->bottom=x.bottom;d->left=min(x.left,y.left);d->right=max(x.right,y.right);return 1;
}
FN(native_gui_GetBoundRect)
void native_gui_GetBoundRect(volatile Rect *d,const volatile Rect *a,const volatile Rect *b)
{
    Rect x,y;bytes_copy(&x,a,16);bytes_copy(&y,b,16);native_gui_NormalizeRect(&x);native_gui_NormalizeRect(&y);
    d->left=min(y.left,x.left);d->top=min(y.top,x.top);d->right=max(y.right,x.right);d->bottom=max(y.bottom,x.bottom);
}
FN(native_gui_SubtractRect)
int native_gui_SubtractRect(volatile Rect *d,const volatile Rect *a,const volatile Rect *b)
{
    Rect x,y;bytes_copy(&x,a,16);bytes_copy(&y,b,16);int n=0;
    if(!native_gui_DoesIntersect(&x,&y)){bytes_copy(d,&x,16);return 1;}
    if(y.top>x.top){d[n].left=x.left;d[n].top=x.top;d[n].right=x.right;d[n].bottom=y.top;++n;x.top=y.top;}
    if(y.bottom<x.bottom){d[n].top=y.bottom;d[n].left=x.left;d[n].right=x.right;d[n].bottom=x.bottom;++n;x.bottom=y.bottom;}
    if(y.left>x.left){d[n].left=x.left;d[n].top=x.top;d[n].right=y.left;d[n].bottom=x.bottom;++n;}
    if(y.right<x.right){d[n].left=y.right;d[n].top=x.top;d[n].right=x.right;d[n].bottom=x.bottom;++n;}
    return n;
}
FN(native_gui_OffsetRect)
void native_gui_OffsetRect(volatile Rect *r,int x,int y)
{ r->left=add32(x,r->left);r->top=add32(y,r->top);r->right=add32(x,r->right);r->bottom=add32(y,r->bottom); }
FN(native_gui_InflateRect)
void native_gui_InflateRect(volatile Rect *r,int x,int y)
{ r->left=sub32(r->left,x);r->top=sub32(r->top,y);r->right=add32(x,r->right);r->bottom=add32(y,r->bottom); }
FN(native_gui_InflateRectToPt)
void native_gui_InflateRectToPt(volatile Rect *r,int x,int y)
{ if(x<r->left)r->left=x;if(y<r->top)r->top=y;if(x>r->right)r->right=x;if(y>r->bottom)r->bottom=y; }
FN(native_gui_PtInRect)
int native_gui_PtInRect(const volatile Rect *r,int x,int y)
{ return x>=r->left && x<=r->right && y>=r->top && y<=r->bottom; }
