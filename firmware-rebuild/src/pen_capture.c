/* SPDX-License-Identifier: Apache-2.0 - native stroke acquisition and drawing.
 * Ordinary C recovery WIP. The shared raw-event receiver is a genuine ROS flag
 * consumer maintained by the event/power recovery; no return-value substitute
 * is provided here. Negative framebuffer coordinates and malformed contexts
 * remain unsupported native domains, reviewed without running them. */
#include "native_pen_recognition.h"
#include "native_gui_ime.h"
#include "native_runtime_integer.h"
#include "native_recovered_calls.h"
#include "gui_event_internal.h"
#include "native_gui_raw_event.h"
int native_ros_set_flg(int,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define CW(a) (*(volatile unsigned*)(a))
#define CI(a) (*(volatile int*)(a))
#define CB(a) (*(volatile unsigned char*)(a))
#define CH(a) (*(volatile unsigned short*)(a))
FN(native_pen_FindCaptureRegion)
int native_pen_FindCaptureRegion(int x,int y)
{
    for(int i=0;i<CI(0x2305fb4u);++i){
        unsigned p=0x2305f74u+(unsigned)i*16u;
        if(x>CI(p)&&x<CI(p+8u)&&y>CI(p+4u)&&y<CI(p+12u))return i;
    }
    return -1;
}
FN(native_pen_DrawPoint)
void native_pen_DrawPoint(int x,int y)
{
    if(x>159||y>239)return;
    unsigned address=0x3c0000u+(unsigned)(y*40)+(unsigned)(x/4);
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
    CB(0x23067c8u+count*2u)=(unsigned char)x;
    CB(0x23067c9u+count*2u)=(unsigned char)y;
}
FN(native_pen_CaptureAndRecognize)
unsigned native_pen_CaptureAndRecognize(void)
{
    unsigned first=1,released=0,pressed=0,release_ticks=0;
    int previous_x=-1,previous_y=0;CW(0x2306fdcu)=0;
    for(;;){
        unsigned event;
        if(first){first=0;event=1;}else event=native_gui_event_WaitRawEvent(1);
        if(event==1){
            released=0;
            unsigned status=CB(0x229230du);
            if(status==3){
                native_gui_event_AcknowledgeTouch();pressed=0;released=1;release_ticks=0;
                if(CI(0x2306fdcu)>1023)CW(0x2306fdcu)=1020;
                if(CI(0x2306fdcu)>5)CW(0x2306fdcu)-=2;
                previous_x=-1;unsigned count=CW(0x2306fdcu);
                if(count&&!(CB(0x23067c8u+(count-1u)*2u)==255&&CB(0x23067c9u+(count-1u)*2u)==0)){
                    write_sample(count,255,0);CW(0x2306fdcu)=count+1u;
                }
                continue;
            }
            unsigned short coordinates[2];
            if(status==1&&!pressed){
                pressed=status;
                if(!CW(0x2305fb8u)&&(unsigned char)native_gui_event_ReadTouchCoordinates(coordinates)&&
                   native_pen_FindCaptureRegion(coordinates[0],coordinates[1])==-1)break;
            }
            if(!(unsigned char)native_gui_event_ReadTouchCoordinates(coordinates))continue;
            if(!CW(0x2305fb8u)&&native_pen_FindCaptureRegion(coordinates[0],coordinates[1])==-1)continue;
            if(CI(0x2306fdcu)>1023)CW(0x2306fdcu)=1022;
            unsigned count=CW(0x2306fdcu);write_sample(count,coordinates[0],coordinates[1]);
            CW(0x2306fdcu)=count+1u;
            if(previous_x!=-1)native_pen_DrawLine(previous_x,previous_y,coordinates[0],coordinates[1]);
            previous_x=coordinates[0];previous_y=coordinates[1];
            native_pen_DrawPoint(coordinates[0],coordinates[1]);native_pen_DrawPoint(coordinates[0]+1,coordinates[1]);
            native_pen_DrawPoint(coordinates[0],coordinates[1]+1);native_pen_DrawPoint(coordinates[0]+1,coordinates[1]+1);
            continue;
        }
        if(!event&&released){
            ++release_ticks;
            int limit=(int)native_runtime_map_divide(CW(0x2305fbcu),250);
            if((int)release_ticks>limit)break;
        }
    }
    if(CI(0x2306fdcu)>1023)CW(0x2306fdcu)=1023;
    unsigned count=CW(0x2306fdcu);write_sample(count,255,255);CW(0x2306fdcu)=count+1u;
    native_ros_set_flg(1,1);CH(0x2306ff4u)=0;
    int result=0;
    if(CW(0x2306fdcu))result=(short)native_pen_Recognize((unsigned char*)0x23067c8u,
        (unsigned)(int)(short)CW(0x2306fdcu),(unsigned short*)0x2306fe0u,(native_pen_context*)0x2305fc4u);
    else result=1;
    native_gui_MemToScreen(0,0,0,0);
    if(result||CH(0x2306fe0u)==65535)return 0;
    for(int i=0;i<=9;++i){
        unsigned address=0x2306fe0u+(unsigned)i*2u,code=CH(address);
        if(code==65535||code<=32){CH(address)=(unsigned short)i;break;}
        if(code<=126)CH(address)=(unsigned short)(code+8192u);
        else if(code<=16512)CH(address)=(unsigned short)i;
    }
    return 0x2306fe0u;
}
