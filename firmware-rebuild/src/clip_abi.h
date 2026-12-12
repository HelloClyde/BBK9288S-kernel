#ifndef PRIVATE_CLIP_ABI_H
#define PRIVATE_CLIP_ABI_H
#include <stddef.h>
typedef unsigned u32;
typedef unsigned char u8;
#include "native_gui_rectangles.h"
typedef native_gui_rectangle Rect;
typedef struct ClipNode { Rect rect;struct ClipNode *next; } ClipNode;
typedef struct native_gui_block_heap { unsigned unit_size;int count,cursor;u32 arena; } BlockHeap;
typedef struct native_gui_clip_region { Rect bound;ClipNode *head,*tail;BlockHeap *heap; } ClipRgn;
_Static_assert(sizeof(Rect)==16 && sizeof(ClipNode)==20 && sizeof(ClipRgn)==28,"region ABI");
_Static_assert(sizeof(BlockHeap)==16 && sizeof(void*)==4,"C33 word/pointer ABI");
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static __attribute__((always_inline)) inline
/* Keep stack-address construction outside the byte loop. The pinned C33
 * scheduler otherwise places ADD(sp,16) between CMP and JREQ when inlined. */
static __attribute__((noinline)) void bytes_copy(volatile void *destination,const volatile void *source,unsigned size)
{ volatile u8 *d=destination;const volatile u8 *s=source;while(size--)*d++=*s++; }
INLINE int min(int a,int b){return a<b?a:b;}
INLINE int max(int a,int b){return a>b?a:b;}
INLINE int add32(int a,int b){return (int)((u32)a+(u32)b);}
INLINE int sub32(int a,int b){return (int)((u32)a-(u32)b);}
void native_gui_SetRectEmpty(volatile Rect*);
void native_gui_CopyRect(volatile Rect*,const volatile Rect*);
int native_gui_IsRectEmpty(const volatile Rect*);
void native_gui_NormalizeRect(volatile Rect*);
int native_gui_IntersectRect(volatile Rect*,const volatile Rect*,const volatile Rect*);
int native_gui_DoesIntersect(const volatile Rect*,const volatile Rect*);
u32 native_gui_block_alloc(u32);
void native_gui_block_free(u32,u32);
void native_runtime_free(u32);
void native_gui_EmptyClipRgn(volatile ClipRgn*);
void native_gui_internal_RecomputeClipBound(volatile ClipRgn*);
#endif
