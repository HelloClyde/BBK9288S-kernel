/* Private draft: factory region list, node-heap lifecycle and edge quirks. */
#include "clip_abi.h"
FN(native_gui_InitBlockDataHeap)
void native_gui_InitBlockDataHeap(volatile BlockHeap *heap,unsigned size,unsigned count)
{ heap->arena=0;heap->unit_size=size+4;heap->count=(int)count; }
FN(native_gui_DestroyBlockDataHeap)
void native_gui_DestroyBlockDataHeap(volatile BlockHeap *heap)
{ native_runtime_free(heap->arena); }
FN(native_gui_InitClipRgn)
void native_gui_InitClipRgn(volatile ClipRgn *r,BlockHeap *heap)
{ native_gui_SetRectEmpty(&r->bound);r->head=0;r->tail=0;r->heap=heap; }
FN(native_gui_GetClipRgnBoundRect)
void native_gui_GetClipRgnBoundRect(volatile ClipRgn *r,volatile Rect *out)
{ bytes_copy(out,r,16); }
FN(native_gui_IsEmptyClipRgn)
int native_gui_IsEmptyClipRgn(const volatile ClipRgn *r){return !r->head;}
FN(native_gui_EmptyClipRgn)
void native_gui_EmptyClipRgn(volatile ClipRgn *r)
{
    volatile ClipNode *node=r->head;
    while(node){ClipNode *next=node->next;native_gui_block_free((u32)r->heap,(u32)node);node=next;}
    native_gui_SetRectEmpty(&r->bound);r->head=0;r->tail=0;
}
FN(native_gui_internal_RecomputeClipBound)
void native_gui_internal_RecomputeClipBound(volatile ClipRgn *r)
{
    volatile ClipNode *node=r->head;
    if(!node){native_gui_SetRectEmpty(&r->bound);return;}
    bytes_copy(r,node,16);
    while((node=node->next)){
        if(r->bound.left>node->rect.left)r->bound.left=node->rect.left;
        if(r->bound.top>node->rect.top)r->bound.top=node->rect.top;
        if(r->bound.right<node->rect.right)r->bound.right=node->rect.right;
        if(r->bound.bottom<node->rect.bottom)r->bound.bottom=node->rect.bottom;
    }
    node=r->head;
    while(node->next){
        if(native_gui_IsRectEmpty(&node->next->rect)){
            ClipNode *remove=node->next;node->next=remove->next;native_gui_block_free((u32)r->heap,(u32)remove);
        }else node=node->next;
    }
    r->tail=(ClipNode*)node;
    if(native_gui_IsRectEmpty(&r->head->rect)){
        ClipNode *remove=r->head;r->head=remove->next;native_gui_block_free((u32)r->heap,(u32)remove);
    }
}
FN(native_gui_SetClipRgn)
int native_gui_SetClipRgn(volatile ClipRgn *r,const volatile Rect *input)
{
    Rect rect;bytes_copy(&rect,input,16);if(native_gui_IsRectEmpty(&rect))return 0;
    native_gui_NormalizeRect(&rect);native_gui_EmptyClipRgn(r);
    volatile ClipNode *node=(void*)native_gui_block_alloc((u32)r->heap);
    bytes_copy(node,&rect,16);node->next=0;r->head=(ClipNode*)node;r->tail=(ClipNode*)node;bytes_copy(r,&rect,16);return 1;
}
FN(native_gui_ClipRgnCopy)
int native_gui_ClipRgnCopy(volatile ClipRgn *d,const volatile ClipRgn *s)
{
    if(d->head)return 0;
    volatile ClipNode *source=s->head;if(!source)return 1;
    volatile ClipNode *node=(void*)native_gui_block_alloc((u32)d->heap);if(!node)return 0;
    d->head=(ClipNode*)node;
    for(;;){
        bytes_copy(node,source,16);if(!source->next)break;
        source=source->next;ClipNode *next=(void*)native_gui_block_alloc((u32)d->heap);
        node->next=next;if(!next)return 0;node=next;
    }
    node->next=0;d->tail=(ClipNode*)node;bytes_copy(d,s,16);return 1;
}
FN(native_gui_ClipRgnIntersect)
int native_gui_ClipRgnIntersect(volatile ClipRgn *d,const volatile ClipRgn *a,const volatile ClipRgn *b)
{
    if(d->head)return 0;
    volatile ClipNode *x=a->head;if(!x)return 1;
    volatile ClipNode *y=b->head;if(!y)return 1;
    volatile ClipNode *node=(void*)native_gui_block_alloc((u32)d->heap);if(!node)return 0;
    node->next=0;d->head=(ClipNode*)node;
    for(;x;x=x->next){
        for(;y;y=y->next){
            Rect intersection;
            if(native_gui_IntersectRect(&intersection,&x->rect,&y->rect)){
                bytes_copy(node,&intersection,16);
                ClipNode *next=(void*)native_gui_block_alloc((u32)d->heap);node->next=next;if(!next)return 0;node=next;
            }
        }
        y=b->head;
    }
    d->tail=(ClipNode*)node;
    if(node->next){native_gui_block_free((u32)d->heap,(u32)node->next);node->next=0;}
    native_gui_internal_RecomputeClipBound(d);return 1;
}
FN(native_gui_AddClipRect)
int native_gui_AddClipRect(volatile ClipRgn *r,const volatile Rect *input)
{
    Rect rect;bytes_copy(&rect,input,16);if(native_gui_IsRectEmpty(&rect))return 0;
    native_gui_NormalizeRect(&rect);
    volatile ClipNode *node=(void*)native_gui_block_alloc((u32)r->heap);if(!node)return 0;
    bytes_copy(node,&rect,16);node->next=0;
    if(r->head)r->tail->next=(ClipNode*)node;else r->head=(ClipNode*)node;
    r->tail=(ClipNode*)node;return 1;
}
FN(native_gui_IntersectClipRect)
int native_gui_IntersectClipRect(volatile ClipRgn *r,const volatile Rect *input)
{
    Rect rect;bytes_copy(&rect,input,16);if(native_gui_IsRectEmpty(&rect))return 0;
    native_gui_NormalizeRect(&rect);
    volatile ClipNode *node=r->head;
    while(node){if(!native_gui_IntersectRect(&node->rect,&node->rect,&rect))native_gui_SetRectEmpty(&node->rect);node=node->next;}
    native_gui_internal_RecomputeClipBound(r);return 1;
}
/* The pinned optimizing scheduler moves an SP-address ADD across CMP/JR.
 * Causal single-step proof is compiler-CCR-proof/causal-validation.json.
 * Keep this algorithm C and disable optimization locally, not globally. */
FN(native_gui_SubtractClipRect)
__attribute__((optnone))
int native_gui_SubtractClipRect(volatile ClipRgn *r,const volatile Rect *input)
{
    if(native_gui_IsRectEmpty(input))return 0;
    Rect rect;bytes_copy(&rect,input,16);native_gui_NormalizeRect(&rect);
    if(!native_gui_DoesIntersect(&r->bound,&rect))return 0;
    volatile ClipNode *node=r->head;
    while(node){
        Rect intersection;
        if(!native_gui_IntersectRect(&intersection,&node->rect,&rect)){node=node->next;continue;}
        ClipNode *next=node->next;Rect pieces[4];int n=0;
        if(rect.top>node->rect.top){pieces[n].left=node->rect.left;pieces[n].top=node->rect.top;pieces[n].right=node->rect.right;pieces[n].bottom=sub32(rect.top,1);++n;node->rect.top=rect.top;}
        if(rect.bottom<node->rect.bottom){pieces[n].top=add32(rect.bottom,1);pieces[n].left=node->rect.left;pieces[n].right=node->rect.right;pieces[n].bottom=node->rect.bottom;++n;node->rect.bottom=rect.bottom;}
        if(rect.left>node->rect.left){pieces[n].left=node->rect.left;pieces[n].top=node->rect.top;pieces[n].right=sub32(rect.left,1);pieces[n].bottom=node->rect.bottom;++n;}
        if(rect.right<node->rect.right){pieces[n].left=add32(rect.right,1);pieces[n].top=node->rect.top;pieces[n].right=node->rect.right;pieces[n].bottom=node->rect.bottom;++n;}
        if(!n)native_gui_SetRectEmpty(&node->rect);else bytes_copy(node,&pieces[0],16);
        for(int i=1;i<n;++i){
            ClipNode *created=(void*)native_gui_block_alloc((u32)r->heap);if(!created)return 0;
            bytes_copy(created,&pieces[i],16);node->next=created;node=created;
        }
        node->next=next;node=next;
    }
    native_gui_internal_RecomputeClipBound(r);return 1;
}
