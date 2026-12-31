/* Inclusive native clip bounds, physical extents and ordered output aliases.
 * Return 1 means wholly inside, -1 means clipped, 0 means rejected. */
#include "native_gui_raster_lines.h"
FN(native_gui_gc_ClipHLine)
int native_gui_gc_ClipHLine(volatile GC *gc,volatile int *x,volatile int *y,volatile int *length)
{
    if(gc->clipping){
        int begin=*x,bound=gc->max_x;if(begin>bound)return 0;
        int row=*y;bound=gc->max_y;if(row>bound)return 0;
        int last=sub32(add32(begin,*length),1);bound=gc->min_x;if(last<bound)return 0;
        bound=gc->min_y;if(row<bound)return 0;
        begin=*x;bound=gc->min_x;
        if(begin>=bound){
            row=*y;bound=gc->min_y;
            if(row>=bound){
                last=sub32(add32(begin,*length),1);bound=gc->max_x;
                if(last<=bound){bound=gc->max_y;if(row<=bound)return 1;}
                begin=*x;
            }
            bound=gc->min_x;
            if(begin>=bound)goto clip_right;
        }
        bound=gc->min_x;begin=*x;
        int removed=sub32(bound,begin);*length=sub32(*length,removed);*x=bound;
clip_right:
        begin=*x;last=sub32(add32(begin,*length),1);bound=gc->max_x;
        if(last>bound)*length=add32(sub32(bound,begin),1);
    }else{
        int begin=*x,bound=gc->width;if(begin>=bound)return 0;
        int row=*y;bound=gc->height;if(row>=bound)return 0;
        int sum=add32(begin,*length);
        /* JRLT immediately after SUB 1 tests signed sum<1, including V.
         * Comparing the wrapped (sum-1) to zero loses that overflow flag. */
        if(sum<=0||row<0)return 0;
        int last;
        begin=*x;
        if(begin>=0){
            row=*y;
            if(row>=0){
                last=sub32(add32(begin,*length),1);bound=gc->width;
                if(last<bound){bound=gc->height;if(row<bound)return 1;}
            }
            begin=*x;if(begin>=0)goto physical_right;
        }
        int old=*length,removed=*x;*length=add32(old,removed);*x=0;
physical_right:
        begin=*x;last=sub32(add32(begin,*length),1);bound=gc->width;
        if(last>=bound)*length=sub32(bound,begin);
    }
    return *length>0?-1:0;
}

FN(native_gui_gc_ClipVLine)
int native_gui_gc_ClipVLine(volatile GC *gc,volatile int *x,volatile int *y,volatile int *length)
{
    if(gc->clipping){
        int col=*x,bound=gc->max_x;if(col>bound)return 0;
        int begin=*y;bound=gc->max_y;if(begin>bound)return 0;
        bound=gc->min_x;if(col<bound)return 0;
        int last=sub32(add32(begin,*length),1);bound=gc->min_y;if(last<bound)return 0;
        col=*x;bound=gc->min_x;
        if(col>=bound){
            begin=*y;bound=gc->min_y;
            if(begin>=bound){
                bound=gc->max_x;
                if(col<=bound){last=sub32(add32(begin,*length),1);bound=gc->max_y;if(last<=bound)return 1;}
                bound=gc->min_y;
                if(begin>=bound)goto clip_bottom;
            }
        }else begin=*y;
        bound=gc->min_y;
        if(begin<bound){
            bound=gc->min_y;begin=*y;int removed=sub32(bound,begin);
            *length=sub32(*length,removed);*y=bound;
        }
clip_bottom:
        begin=*y;last=sub32(add32(begin,*length),1);bound=gc->max_y;
        /* Factory partial-clip branch omits HLine's +1 here. */
        if(last>bound)*length=sub32(bound,begin);
    }else{
        int begin=*y,bound=gc->height;if(begin>=bound)return 0;
        int col=*x;bound=gc->width;if(col>=bound)return 0;
        int sum=add32(begin,*length);if(sum<=0||col<0)return 0;
        int last;
        begin=*y;
        if(begin>=0){
            col=*x;
            if(col>=0){
                last=sub32(add32(begin,*length),1);bound=gc->height;
                if(last<bound){bound=gc->width;if(col<bound)return 1;}
            }
            begin=*y;if(begin>=0)goto physical_bottom;
        }
        int old=*length,removed=*y;*length=add32(old,removed);*y=0;
physical_bottom:
        begin=*y;last=sub32(add32(begin,*length),1);bound=gc->height;
        if(last>=bound)*length=sub32(bound,begin);
    }
    return *length>0?-1:0;
}

FN(native_gui_gc_ClipBox)
int native_gui_gc_ClipBox(volatile GC *gc,volatile int *x,volatile int *y,volatile int *width,volatile int *height)
{
    if(*width==1)return native_gui_gc_ClipVLine(gc,x,y,height);
    if(*height==1)return native_gui_gc_ClipHLine(gc,x,y,width);
    if(gc->clipping){
        int left=*x,bound=gc->max_x;if(left>bound)return 0;
        int top=*y;bound=gc->max_y;if(top>bound)return 0;
        int last=sub32(add32(left,*width),1);bound=gc->min_x;if(last<bound)return 0;
        last=sub32(add32(top,*height),1);bound=gc->min_y;if(last<bound)return 0;
        left=*x;bound=gc->min_x;
        if(left>=bound){
            top=*y;bound=gc->min_y;
            if(top>=bound){
                last=sub32(add32(left,*width),1);bound=gc->max_x;
                if(last<=bound){last=sub32(add32(top,*height),1);bound=gc->max_y;if(last<=bound)return 1;}
                left=*x;
            }
            bound=gc->min_x;
            if(left>=bound)goto clip_top;
        }
        bound=gc->min_x;left=*x;int removed=sub32(bound,left);*width=sub32(*width,removed);*x=bound;
clip_top:
        top=*y;bound=gc->min_y;
        if(top<bound){int removed=sub32(bound,top);*height=sub32(*height,removed);*y=gc->min_y;}
        left=*x;last=sub32(add32(left,*width),1);bound=gc->max_x;
        if(last>bound)*width=sub32(bound,left);
        top=*y;last=sub32(add32(top,*height),1);bound=gc->max_y;
        if(last>bound)*height=sub32(bound,top);
    }else{
        int left=*x,bound=gc->width;if(left>=bound)return 0;
        int top=*y;bound=gc->height;if(top>=bound)return 0;
        int sum=add32(left,*width);if(sum<=0)return 0;
        sum=add32(top,*height);if(sum<=0)return 0;
        int last;
        left=*x;
        if(left>=0){
            top=*y;
            if(top>=0){
                last=sub32(add32(left,*width),1);bound=gc->width;
                if(last<bound){last=sub32(add32(top,*height),1);bound=gc->height;if(last<bound)return 1;}
            }
            left=*x;if(left>=0)goto physical_top;
        }
        int old=*width,removed=*x;*width=add32(old,removed);*x=0;
physical_top:
        top=*y;if(top<0){*height=add32(*height,*y);*y=0;}
        left=*x;last=sub32(add32(left,*width),1);bound=gc->width;
        if(last>=bound)*width=sub32(bound,left);
        top=*y;last=sub32(add32(top,*height),1);bound=gc->height;
        if(last>=bound)*height=sub32(bound,top);
    }
    if(*width<=0)return 0;
    return *height>0?-1:0;
}
