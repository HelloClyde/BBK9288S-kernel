/* SPDX-License-Identifier: Apache-2.0
 * Native ellipse and sector drawing, including the original split on axes. */
#include "gui_ellipse_common.h"
#include "native_runtime_soft.h"
void native_gui_NormalizeEllipseAngles(volatile int *,volatile int *);
sf_u32 native_gui_DegreeCos(int);
sf_u32 native_gui_DegreeSin(int);
sf_u32 native_gui_DegreeTan(int);
sf_u64 native_runtime_Pow(sf_u64,sf_u64);
sf_u64 native_runtime_Sqrt(sf_u64);
sf_u64 native_runtime_DoubleAbsolute(sf_u64);

static sf_u64 ellipse_projection(int angle,int rx,int ry)
{
    const sf_u64 one=0x3ff0000000000000ULL,two=0x4000000000000000ULL;
    sf_u64 x2=native_runtime_Pow(native_soft_int_to_double(rx),two);
    sf_u64 t2=native_runtime_Pow(native_soft_float_to_double(native_gui_DegreeTan(angle)),two);
    sf_u64 y2=native_runtime_Pow(native_soft_int_to_double(ry),two);
    sf_u64 a=native_soft_double_div(one,x2);
    sf_u64 b=native_soft_double_div(t2,y2);
    sf_u64 sum=native_soft_double_add(a,b);
    return native_runtime_Sqrt(native_soft_double_div(one,sum));
}

static void ellipse_factors(int angle,int rx,int ry,sf_u32 *fx,sf_u32 *fy)
{
    /* The original evaluates both projections separately, in this order. */
    sf_u64 factor=ellipse_projection(angle,rx,ry);
    sf_u32 c=native_gui_DegreeCos(angle);
    sf_u64 magnitude=native_runtime_DoubleAbsolute(native_soft_float_to_double(native_gui_DegreeCos(angle)));
    sf_u64 numerator=native_soft_double_mul(factor,native_soft_float_to_double(c));
    sf_u64 denominator=native_soft_double_mul(magnitude,native_soft_int_to_double(rx));
    *fx=native_soft_double_to_float(native_soft_double_div(numerator,denominator));

    factor=ellipse_projection(angle,rx,ry);
    sf_u64 tangent=native_runtime_DoubleAbsolute(native_soft_float_to_double(native_gui_DegreeTan(angle)));
    sf_u32 s=native_gui_DegreeSin(angle);
    magnitude=native_runtime_DoubleAbsolute(native_soft_float_to_double(native_gui_DegreeSin(angle)));
    numerator=native_soft_double_mul(factor,tangent);
    numerator=native_soft_double_mul(numerator,native_soft_float_to_double(s));
    denominator=native_soft_double_mul(magnitude,native_soft_int_to_double(ry));
    *fy=native_soft_double_to_float(native_soft_double_div(numerator,denominator));
}

static int scaled_coordinate(int base,int radius,sf_u32 fraction)
{
    sf_u32 offset=native_soft_float_mul(fraction,native_soft_int_to_float(radius));
    return native_soft_float_to_int(native_soft_float_add(offset,native_soft_int_to_float(base)));
}

static int remainder(int angle,unsigned divider)
{
    return (int)native_runtime_signed_remainder((unsigned)angle,divider);
}
static int ellipse_x(int x,int rx,int angle)
{
    if(!remainder(angle,90) && remainder(angle,180))return x;
    return scaled_coordinate(x,rx,native_gui_DegreeCos(angle));
}
static int ellipse_y(int y,int ry,int angle)
{
    if(!remainder(angle,180))return y;
    return scaled_coordinate(y,ry,native_soft_float_neg(native_gui_DegreeSin(angle)));
}

static void ellipse_pieces(volatile DC *dc,int x,int y,int rx,int ry,int start,int end,unsigned fill)
{
    int previous=start;
    for(int next=add32(start,1);next<=end;next=add32(next,1)){
        if(remainder(next,90) && next!=end)continue;
        int ax,ay,bx,by;
        sf_u32 fx,fy;
        if(!remainder(next,90) && remainder(previous,90)){
            ellipse_factors(previous,rx,ry,&fx,&fy);
            ax=scaled_coordinate(x,rx,fx);
            ay=scaled_coordinate(y,ry,native_soft_float_neg(fy));
            bx=ellipse_x(x,rx,next);
            by=ellipse_y(y,ry,next);
        }else if(next==end && remainder(next,90)){
            ellipse_factors(next,rx,ry,&fx,&fy);
            ax=ellipse_x(x,rx,previous);
            ay=ellipse_y(y,ry,previous);
            bx=scaled_coordinate(x,rx,fx);
            by=scaled_coordinate(y,ry,native_soft_float_neg(fy));
        }else{
            ax=ellipse_x(x,rx,previous);
            ay=ellipse_y(y,ry,previous);
            bx=ellipse_x(x,rx,next);
            by=ellipse_y(y,ry,next);
        }
        sector(dc,x,y,rx,ry,ax,ay,bx,by,fill);
        previous=next;
    }
}

static void whole_ellipse(volatile DC *dc,int x,int y,int rx,int ry,unsigned fill)
{
    if(!fill){oval(dc,x,y,rx,ry);return;}
    if(rx>ry){
        for(int i=ry;i>=0;--i)oval(dc,x,y,rx,i);
        native_gui_gal_output->draw_hline((volatile GC *)dc->gc,sub32(x,rx),y,add32(rx,rx),D32(dc,BBK_DC_AT(pen_colour)));
    }else{
        for(int i=rx;i>=0;--i)oval(dc,x,y,i,ry);
        native_gui_gal_output->draw_vline((volatile GC *)dc->gc,x,sub32(y,ry),add32(ry,ry),D32(dc,BBK_DC_AT(pen_colour)));
    }
}

FN(native_gui_Ellipse)
void native_gui_Ellipse(int handle,int x,int y,int rx,int ry,int start,int sweep,unsigned fill)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    if(handle && dc->flags==0x82u && !native_gui_internal_RefreshDCClip(dc,0))return;
    x=ellipse_coordinate(dc,x,0);y=ellipse_coordinate(dc,y,4);
    Rect bound={sub32(x,rx),sub32(y,ry),add32(add32(x,rx),1),add32(add32(y,ry),1)};
    native_gui_NormalizeRect(&bound);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;
    u32 saved;
    native_gui_gal_output->get_foreground((volatile GC *)dc->gc,&saved);
    ellipse_pen(dc,0,0);
    int delta=sweep;
    native_gui_NormalizeEllipseAngles(&start,&sweep);
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        set_node_clip(dc,node);
        if(start==sweep){
            whole_ellipse(dc,x,y,rx,ry,fill);
            continue;
        }
        if(delta>0 && start>sweep)sweep=add32(sweep,360);
        if(delta<0 && start>sweep){
            int old=start;
            start=sub32(start,360);
            if(sub32(start,sweep)!=delta){start=sweep;sweep=old;}
        }
        ellipse_pieces(dc,x,y,rx,ry,start,sweep,fill);
    }
    ellipse_pen(dc,saved,1);
}
