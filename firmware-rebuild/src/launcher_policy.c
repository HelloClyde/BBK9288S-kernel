/* SPDX-License-Identifier: Apache-2.0
 * Factory launcher/category/list policy. Native quirks are kept where defined.
 * RAM addresses are fixed firmware objects, and every potentially aliased
 * machine load remains explicit. No window/message/FS provider is stubbed here.
 */
#include "native_launcher.h"
LAUNCH_FN(native_launcher_visibility)
void native_launcher_visibility(unsigned shell,unsigned home)
{
    L_W(0x238074c)=shell?1:0;
    native_gui_ShowWindow(L_W(0x2380668),shell?0x100:0);
    L_W(0x23807a8)=home?1:0;
    L_W(0x2380750)=home?1:0;
    native_gui_ShowWindow(L_W(0x238066c),home?0x100:0);
}
LAUNCH_FN(native_launcher_empty_hook)
void native_launcher_empty_hook(void) {}
LAUNCH_FN(native_launcher_create_list)
unsigned native_launcher_create_list(unsigned window)
{
    return native_gui_CreateWindowEx(0x21e5828,0x21e5830,0x0808e201,0,230,
        0,46,160,(int)(L_W(0x23806d8)-66u),window,0);
}
LAUNCH_FN(native_launcher_select_category)
void native_launcher_select_category(unsigned window,unsigned category,unsigned previous)
{
    unsigned child=native_gui_GetDlgItem(window,230);
    L_B(0x2380754+previous)=(unsigned char)(unsigned)native_gui_SendMessage(child,0xf19f,0,0);
    if(L_B(0x2380754+previous)==255)L_B(0x2380754+previous)=0;
    native_gui_SendMessage(child,0xf184,0,0);
    native_gui_InvalidateRect(child,0,1);
    native_launcher_populate_builtin(child,category);
    native_launcher_populate_downloaded(child,category);
    native_gui_SendMessage(child,0xf19e,L_B(0x2380754+category),0);
    native_gui_SendMessage(child,0xf1b4,category==4?0x21d9484:0,0);
}
LAUNCH_FN(native_launcher_populate_builtin)
void native_launcher_populate_builtin(unsigned child,unsigned category)
{
    unsigned base;
    switch(category){
    case 0:case 1:case 2:case 3:case 4:base=0x21e75e0;break;
    case 5:base=0x22a4368;break;
    case 6:case 7:case 8:base=0x21e8600;break;
    case 9:base=0x21e8758;break;
    default:return;
    }
    int count=(int)L_W(0x23808d4+category*4u);
    launcher_list_item item={0,0,1,0};
    for(int index=0;index<count;++index){
        unsigned record=base+(unsigned)index*344u;
        /* The factory copies each title to a temporary buffer and then passes
         * the ORIGINAL title pointer. Keep the copy's valid-string domain. */
        char title[32];native_runtime_strcpy(L_ADDR(title),record+308u);
        item.string=record+308u;item.icon=L_W(record+340u);
        if(!item.icon)item.icon=0x21cf358;
        native_gui_SendMessage(child,0xf180,0,L_ADDR(&item));
    }
}
LAUNCH_FN(native_launcher_filter_builtin)
void native_launcher_filter_builtin(void)
{
    unsigned mask=native_launcher_backend_access_mask();
    L_W(0x23808e8)=0;
    for(unsigned index=0;index<30;++index,mask>>=1){
        if(mask&1u){
            native_runtime_memcpy(0x22a4368+L_W(0x23808e8)*344u,0x21e75e0+index*344u,344);
            L_W(0x23808e8)=L_W(0x23808e8)+1u;
        }
    }
    L_W(0x23808c0)=0x22a4368;
}
LAUNCH_FN(native_launcher_populate_downloaded)
void native_launcher_populate_downloaded(unsigned child,unsigned category)
{
    launcher_list_item item={0,0,1,0};
    for(int index=0;index<(int)L_W(0x22e2ed8+category*4u);++index){
        unsigned builtin=0,count=0;
        if(category==3 && L_W(0x2380794) && (unsigned)index==L_W(0x238079c)){
            builtin=0x21e4150;count=8;
        }else if(category==6 && L_W(0x2380798) && (unsigned)index==L_W(0x23807a0)){
            builtin=0x21e4c10;count=9;
        }
        if(count){
            for(unsigned n=0;n<count;++n){
                item.string=builtin+n*344u+308u;item.icon=L_W(builtin+n*344u+340u);
                native_gui_SendMessage(child,0xf180,0,L_ADDR(&item));
            }
            index=(int)((unsigned)index+count-1u);
        }else{
            item.string=0x22a6de8+category*24600u+(unsigned)index*820u;
            item.icon=item.string+292u;
            native_gui_SendMessage(child,0xf180,0,L_ADDR(&item));
        }
    }
}
LAUNCH_FN(native_launcher_select_entry)
void native_launcher_select_entry(unsigned packed_or_path,unsigned downloaded)
{
    if(downloaded)native_runtime_strcpy(0x22a6c38,downloaded);
    else{
        unsigned category=(unsigned)((int)packed_or_path>>16);
        unsigned index=(unsigned)(int)(short)packed_or_path;
        native_runtime_memcpy(0x22a6c30,L_W(0x23808ac+category*4u)+index*344u,344);
    }
}
LAUNCH_FN(native_launcher_enqueue)
unsigned native_launcher_enqueue(unsigned index,unsigned path,unsigned parameter)
{
    native_runtime_memset(0x22a6c30,0,344);
    if(!L_W(0x23807a8)){
        native_gui_PostMessage(native_gui_desk_FirstVisible(),0x7fe,0,0);
        L_W(0x23807ac)=1;
    }
    native_launcher_visibility(1,0);
    L_W(0x22a431c)=L_W(0x22a6dd4);
    L_B(0x22a6c28)=(unsigned char)index;
    if((int)index<(int)L_W(0x23808d4+L_W(0x22a6dd4)*4u))
        native_launcher_select_entry(((unsigned)(unsigned short)L_W(0x22a431c)<<16)|(unsigned short)index,0);
    else{
        L_B(0x22a6c30)=1;
        native_launcher_select_entry(0,path);
    }
    if(!L_W(0x23807ac))native_gui_PostMessage(L_W(0x238066c),0x7f6,L_W(0x23807ac),parameter);
    return 1;
}
LAUNCH_FN(native_launcher_grid_hit)
int native_launcher_grid_hit(int x,int y,int left,int top,int step_x,int step_y,
                            int width,int height,int columns,int rows,int total)
{
    unsigned dx=(unsigned)x-(unsigned)left,dy=(unsigned)y-(unsigned)top;
    int row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
    int base=(int)((unsigned)row*(unsigned)step_y+(unsigned)top);
    if(y<=base)row=-1;
    else{
        row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
        base=(int)((unsigned)row*(unsigned)step_y+(unsigned)top+(unsigned)height);
        if(y>=base)row=-1;
        else row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
    }
    int column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
    base=(int)((unsigned)column*(unsigned)step_x+(unsigned)left);
    if(x<=base)column=-1;
    else{
        column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
        base=(int)((unsigned)column*(unsigned)step_x+(unsigned)left+(unsigned)width);
        if(x>=base)column=-1;
        else column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
    }
    if(row>rows)row=-1;if(column>columns)column=-1;
    int result=(int)((unsigned)row*(unsigned)columns+(unsigned)column);
    if(row<0 || column<0 || result<0 || result>total)return -1;
    return result;
}
static void draw_selected(unsigned dc,unsigned category)
{
    unsigned x=native_runtime_signed_remainder(category,5)<<5;
    unsigned y=native_runtime_map_divide(category,5)*23u;
    native_gui_backend_BasicPutSubImage(dc,(int)x,(int)y,32,23,0x21d4d70,(int)x,(int)y);
}
LAUNCH_FN(native_launcher_draw_tabs)
void native_launcher_draw_tabs(void)
{
    volatile DC *dc=native_gui_GetClientDC(L_W(0x238066c));
    native_gui_SetInstantPaint(1);
    native_gui_backend_DrawBitmap(L_ADDR(dc),0,0,160,46,0x21d4630);
    draw_selected(L_ADDR(dc),L_W(0x22a6dd4));
    native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}
LAUNCH_FN(native_launcher_main_create)
void native_launcher_main_create(volatile native_gui_main_create *out)
{
    out->style=0x08000000;out->exstyle=0;out->caption=0x21e5970;
    out->menu=0;out->icon=0;out->left=0;out->top=0;
    out->right=(int)L_W(0x23806d4);out->bottom=(int)(L_W(0x23806d8)-21u);
    out->callback=native_home_proc;out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;out->host=0;
}
