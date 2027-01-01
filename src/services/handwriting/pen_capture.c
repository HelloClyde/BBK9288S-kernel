/* SPDX-License-Identifier: Apache-2.0 - native stroke acquisition and drawing.
 * Ordinary C recovery WIP. The shared raw-event receiver is a genuine ROS flag
 * consumer maintained by the event/power recovery; no return-value substitute
 * is provided here. Negative framebuffer coordinates and malformed contexts
 * remain unsupported native domains, reviewed without running them. */
#include "native_ros_flag_calls.h"
#include "native_lcd_pixels.h"
#include "native_touch_state.h"
#include "native_pen_capture_ram.h"
#include "native_pen_recognition.h"
#include "native_gui_ime.h"
#include "native_runtime_integer.h"
#include "native_recovered_calls.h"
#include "gui_event_internal.h"
#include "native_gui_raw_event.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define CW(a) (*(volatile unsigned*)(a))
#define CI(a) (*(volatile int*)(a))
#define CB(a) (*(volatile unsigned char*)(a))
#define CH(a) (*(volatile unsigned short*)(a))
FN(native_pen_FindCaptureRegion)
int native_pen_FindCaptureRegion(int x,int y)
{
    for(int i=0;i<CI(PEN_STATE_ADDR(region_count));++i){
        unsigned p=PEN_REGION_ADDR((unsigned)i);
        if(x>CI(p)&&x<CI(p+8u)&&y>CI(p+4u)&&y<CI(p+12u))return i;
    }
    return -1;
}
FN(native_pen_DrawPoint)
void native_pen_DrawPoint(int x,int y)
{
    if(x>=BBK_PORTRAIT_WIDTH||y>=BBK_PORTRAIT_HEIGHT)return;
    unsigned address=BBK_LCD_PORTRAIT+(unsigned)(y*BBK_PORTRAIT_PITCH)+(unsigned)(x/BBK_PACKED_PIXELS);
    unsigned shift=(3u-((unsigned)x&3u))*2u;
    volatile unsigned char *pixel=(volatile unsigned char*)address;
    *pixel=(unsigned char)(*pixel&~(3u<<shift));
}
FN(native_pen_DrawLine)
void native_pen_DrawLine(int x,int y,int end_x,int end_y)
{
    int dx=end_x>x?end_x-x:x-end_x,sx=end_x>x?1:-1;
    int dy=end_y>y?end_y-y:y-end_y,sy=end_y>y?1:-1;
    int major=dx,minor=dy,steep=0;
    if(dy>dx){major=dy;minor=dx;steep=1;}
    int error=minor*2-major;
    for(int i=1;i<=major;++i){
        native_pen_DrawPoint(x,y);native_pen_DrawPoint(x+1,y);
        native_pen_DrawPoint(x,y+1);native_pen_DrawPoint(x+1,y+1);
        while(error>=0){if(steep)x+=sx;else y+=sy;error-=major*2;}
        if(steep)y+=sy;else x+=sx;
        error+=minor*2;
    }
}
FN(native_pen_Recognize)
int native_pen_Recognize(unsigned char *points,unsigned unused,unsigned short *output,native_pen_context *context)
{
    (void)unused;
    if(points[0]==255&&points[1]==255)return 1;
    native_pen_NormalizeStrokeFeatures(points,0,context);
    native_pen_ExtractDirectionFeatures(points,0,context);
    native_pen_EvaluateCandidates(output,context);return 0;
}
static void write_sample(unsigned count,unsigned x,unsigned y)
{
    CB(PEN_SAMPLE_ADDR(count,x))=(unsigned char)x;
    CB(PEN_SAMPLE_ADDR(count,y))=(unsigned char)y;
}
FN(native_pen_CaptureAndRecognize)
unsigned native_pen_CaptureAndRecognize(void)
{
    unsigned first=1,released=0,pressed=0,release_ticks=0;
    int previous_x=-1,previous_y=0;CW(PEN_POINT_COUNT_ADDR)=0;
    for(;;){
        unsigned event;
        if(first){first=0;event=1;}else event=native_gui_event_WaitRawEvent(1);
        if(event==1){
            released=0;
            unsigned status=native_input_TouchPacket.state;
            if(status==3){
                native_gui_event_AcknowledgeTouch();pressed=0;released=1;release_ticks=0;
                if(CI(PEN_POINT_COUNT_ADDR)>=BBK_PEN_SAMPLES)CW(PEN_POINT_COUNT_ADDR)=BBK_PEN_SAMPLES-4;
                if(CI(PEN_POINT_COUNT_ADDR)>5)CW(PEN_POINT_COUNT_ADDR)-=2;
                previous_x=-1;unsigned count=CW(PEN_POINT_COUNT_ADDR);
                if(count&&!(CB(PEN_SAMPLE_ADDR(count-1u,x))==255&&CB(PEN_SAMPLE_ADDR(count-1u,y))==0)){
                    write_sample(count,255,0);CW(PEN_POINT_COUNT_ADDR)=count+1u;
                }
                continue;
            }
            unsigned short coordinates[2];
            if(status==1&&!pressed){
                pressed=status;
                if(!CW(PEN_STATE_ADDR(full_screen))&&(unsigned char)native_gui_event_ReadTouchCoordinates(coordinates)&&
                   native_pen_FindCaptureRegion(coordinates[0],coordinates[1])==-1)break;
            }
            if(!(unsigned char)native_gui_event_ReadTouchCoordinates(coordinates))continue;
            if(!CW(PEN_STATE_ADDR(full_screen))&&native_pen_FindCaptureRegion(coordinates[0],coordinates[1])==-1)continue;
            if(CI(PEN_POINT_COUNT_ADDR)>=BBK_PEN_SAMPLES)CW(PEN_POINT_COUNT_ADDR)=BBK_PEN_SAMPLES-2;
            unsigned count=CW(PEN_POINT_COUNT_ADDR);write_sample(count,coordinates[0],coordinates[1]);
            CW(PEN_POINT_COUNT_ADDR)=count+1u;
            if(previous_x!=-1)native_pen_DrawLine(previous_x,previous_y,coordinates[0],coordinates[1]);
            previous_x=coordinates[0];previous_y=coordinates[1];
            native_pen_DrawPoint(coordinates[0],coordinates[1]);native_pen_DrawPoint(coordinates[0]+1,coordinates[1]);
            native_pen_DrawPoint(coordinates[0],coordinates[1]+1);native_pen_DrawPoint(coordinates[0]+1,coordinates[1]+1);
            continue;
        }
        if(!event&&released){
            ++release_ticks;
            int limit=(int)native_runtime_map_divide(CW(PEN_STATE_ADDR(release_delay)),250);
            if((int)release_ticks>limit)break;
        }
    }
    if(CI(PEN_POINT_COUNT_ADDR)>=BBK_PEN_SAMPLES)CW(PEN_POINT_COUNT_ADDR)=BBK_PEN_SAMPLES-1;
    unsigned count=CW(PEN_POINT_COUNT_ADDR);write_sample(count,255,255);CW(PEN_POINT_COUNT_ADDR)=count+1u;
    native_ros_set_flg(1,1);CH(PEN_CANDIDATE_ADDR(BBK_PEN_CANDIDATES))=0;
    int result=0;
    if(CW(PEN_POINT_COUNT_ADDR))result=(short)native_pen_Recognize((unsigned char*)PEN_SAMPLE_ADDR(0,x),
        (unsigned)(int)(short)CW(PEN_POINT_COUNT_ADDR),(unsigned short*)PEN_CANDIDATES_ADDR,(native_pen_context*)PEN_STATE_ADDR(context));
    else result=1;
    native_gui_MemToScreen(0,0,0,0);
    if(result||CH(PEN_CANDIDATES_ADDR)==65535)return 0;
    for(int i=0;i<BBK_PEN_CANDIDATES;++i){
        unsigned address=PEN_CANDIDATE_ADDR((unsigned)i),code=CH(address);
        /* The original initializes its terminator before the loop. The
         * backward branch skips that initialization, so it stays zero
         * even after valid candidates. Preserve the halfword re-reads. */
        if(code==0xffffu||code<=0x20u){CH(address)=0;break;}
        code=CH(address);
        if(code<=0x7eu)CH(address)=(unsigned short)(CH(address)+0x2000u);
        else if(code<=0x4080u){CH(address)=0;break;}
    }
    return PEN_CANDIDATES_ADDR;
}

__attribute__((used,aligned(4),section(".bss.native_pen_state")))
__typeof__(native_pen_state) native_pen_state;
_Static_assert(sizeof(native_pen_state)==2136,"native_pen_state extent");

__attribute__((used,aligned(4),section(".bss.native_pen_points")))
__typeof__(native_pen_points) native_pen_points;
_Static_assert(sizeof(native_pen_points)==2048,"native_pen_points extent");

__attribute__((used,aligned(4),section(".bss.native_pen_point_count")))
__typeof__(native_pen_point_count) native_pen_point_count;
_Static_assert(sizeof(native_pen_point_count)==4,"native_pen_point_count extent");

__attribute__((used,aligned(4),section(".bss.native_pen_candidates")))
__typeof__(native_pen_candidates) native_pen_candidates;
_Static_assert(sizeof(native_pen_candidates)==22,"native_pen_candidates extent");
