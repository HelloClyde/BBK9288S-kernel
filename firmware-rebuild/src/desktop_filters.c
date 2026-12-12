/* Native filter slots, hit selection, keyboard routing and post broadcasts. */
#include "desktop_abi.h"
FN(native_gui_desk_InitFilters)
void native_gui_desk_InitFilters(void)
{
    for(unsigned i=0;i<5;i++){native_gui_desk_filters[i*2]=0;native_gui_desk_filters[i*2+1]=0;}
    for(unsigned i=0;i<5;i++){native_gui_desk_input_filters[i*2]=0;native_gui_desk_input_filters[i*2+1]=0;}
}
FN(native_gui_desk_SetPreprocessor)
u32 native_gui_desk_SetPreprocessor(u32 hook)
{u32 previous=native_gui_desk_preprocessor;native_gui_desk_preprocessor=hook;return previous;}
FN(native_gui_desk_FindInputFilter)
unsigned native_gui_desk_FindInputFilter(void)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){
        if(DRAWABLE(n->window))for(unsigned i=0;i<=4;++i)if(n->window==native_gui_desk_input_filters[2*i])return i;
    }
    return 255;
}
FN(native_gui_desk_RegisterFilter)
u32 native_gui_desk_RegisterFilter(u32 owner,u32 callback)
{
    for(unsigned i=0;i<=4;++i)if(!native_gui_desk_filters[2*i]){
        native_gui_desk_filters[2*i]=owner;native_gui_desk_filters[2*i+1]=callback;return i;}
    return 0xffffffffu;
}
FN(native_gui_desk_RegisterInputFilter)
u32 native_gui_desk_RegisterInputFilter(u32 owner,u32 callback)
{
    for(unsigned i=0;i<=4;++i){
        if(!native_gui_desk_input_filters[2*i]){
            native_gui_desk_input_filters[2*i]=owner;native_gui_desk_input_filters[2*i+1]=callback;
            native_gui_desk_input_selected=(u8)native_gui_desk_FindInputFilter();return i+5;}
        if(native_gui_desk_input_filters[2*i]==owner)return i+5;
    }
    return 0xffffffffu;
}
FN(native_gui_desk_UnregisterFilter)
u32 native_gui_desk_UnregisterFilter(unsigned index)
{
    if(index>9)return 0xffffffffu;
    if(index>4){
        index-=5;if(!native_gui_desk_input_filters[2*index])return 0xffffffffu;
        native_gui_desk_input_filters[2*index]=0;native_gui_desk_input_filters[2*index+1]=0;
        native_gui_desk_input_selected=(u8)native_gui_desk_FindInputFilter();return 0;
    }
    if(!native_gui_desk_filters[2*index])return 0xffffffffu;
    native_gui_desk_filters[2*index]=0;native_gui_desk_filters[2*index+1]=0;return 0;
}
FN(native_gui_desk_NotifyFilters)
void native_gui_desk_NotifyFilters(u32 unused,u32 message,u32 wp,u32 lp)
{
    (void)unused;
    for(unsigned i=0;i<=4;++i){u32 owner=native_gui_desk_filters[2*i];
        if(owner){DeskProc callback=(DeskProc)native_gui_desk_filters[2*i+1];callback(owner,message,wp,lp);}}
}
FN(native_gui_desk_InputFilter)
unsigned native_gui_desk_InputFilter(u32 unused,u32 message,u32 wp,u32 lp)
{
    (void)unused;unsigned index=native_gui_desk_input_selected;if(index==255)return 1;
    DeskProc callback=(DeskProc)native_gui_desk_input_filters[2*index+1];return callback(native_gui_desk_input_filters[2*index],message,wp,lp)==1;
}
FN(native_gui_desk_WindowAt)
u32 native_gui_desk_WindowAt(int x,int y)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;Rect rect;
        native_gui_internal_OuterRectToScreen(window,&rect);if(native_gui_PtInRect(&rect,x,y)&&DRAWABLE(window))return window;}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;Rect rect;
        native_gui_internal_OuterRectToScreen(window,&rect);if(native_gui_PtInRect(&rect,x,y)&&DRAWABLE(window))return window;}
    return 0;
}
FN(native_gui_desk_CheckQuit)
u32 native_gui_desk_CheckQuit(u32 key)
{ if(key==14){native_gui_backend_TerminateGUI();native_runtime_backend_exit(-1);}return 0; }
FN(native_gui_desk_Keyboard)
u32 native_gui_desk_Keyboard(unsigned message,u32 wp,u32 lp)
{
    if(message==0x10 && (lp&12) && (lp&0x30))return native_gui_desk_CheckQuit(wp);
    u32 window=native_gui_desk_pinned;
    if(window){native_gui_desk_NotifyFilters(window,message,wp,lp);native_gui_PostMessage(native_gui_desk_pinned,message,wp,lp);return 0;}
    window=native_gui_desk_active;
    if(window){native_gui_desk_NotifyFilters(window,message,wp,lp);native_gui_PostMessage(native_gui_desk_active,message,wp,lp);return 0;}
    native_gui_desk_NotifyFilters(0,message,wp,lp);native_gui_SendMessage(0,message+0xda,wp,lp);return 0;
}
FN(native_gui_desk_PostBroadcast)
u32 native_gui_desk_PostBroadcast(u32 message)
{
    unsigned count=0;
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(KIND(window)!=0x12){native_gui_PostMessage(window,W32(message,4),W32(message,8),W32(message,12));++count;}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(KIND(window)!=0x12){native_gui_PostMessage(window,W32(message,4),W32(message,8),W32(message,12));++count;}}
    return count;
}
