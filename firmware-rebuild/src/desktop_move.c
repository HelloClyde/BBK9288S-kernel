/* Window move saves/restores pixels with BitBlt;
 * all geometry, clipping, callbacks and posted-message draining execute C. */
#include "desktop_abi.h"
#include "native_gui_bitblt.h"
#include "native_window_fields.h"
#include "native_recovered_calls.h"
FN(native_gui_desk_MoveMain)
void native_gui_desk_MoveMain(u32 window,u32 requested)
{
    Rect old_outer,old_client,saved_outer,difference[4],outside[4],outer,client,desktop_damage;
    native_message message;
    bytes_copy(&old_outer,(void*)GUI_WINDOW_ADDR(window,outer),sizeof(old_outer));
    bytes_copy(&old_client,(void*)GUI_WINDOW_ADDR(window,client),sizeof(old_client));
    bytes_copy(&saved_outer,&old_outer,sizeof(saved_outer));
    int count=(int)native_gui_SubtractRect(difference,&old_outer,(void*)requested);
    int outside_count=(int)native_gui_SubtractRect(outside,&old_outer,&native_gui_visible_desktop);
    volatile DC *dc=native_gui_GetDC(window),*saved=native_gui_CreateCompatibleDC(dc);
    native_gui_BitBlt((int)(unsigned)dc,0,0,add32(sub32(saved_outer.right,saved_outer.left),1),
        add32(sub32(saved_outer.bottom,saved_outer.top),1),(int)(unsigned)saved,0,0,0);
    native_gui_ReleaseDC(dc);native_gui_SendMessage(window,0x22,requested,0);
    native_gui_internal_RebuildAllVisible();dc=native_gui_GetDC(window);
    native_gui_BitBlt((int)(unsigned)saved,0,0,add32(sub32(saved_outer.right,saved_outer.left),1),
        add32(sub32(saved_outer.bottom,saved_outer.top),1),(int)(unsigned)dc,0,0,0);
    native_gui_DeleteCompatibleDC(saved);native_gui_ReleaseDC(dc);
    for(int i=0;i<outside_count;i++)
        if(native_gui_desk_RedrawRects(window,&outside[i],&saved_outer,&old_client))native_gui_PostMessage(window,0xb1,0,0);
    if(!(GUI_WINDOW_WORD(window,extra_style)&8))
        for(volatile ZNode *node=native_gui_z_topmost.root;node;node=node->link){
            u32 other=node->window;if(other!=window&&DRAWABLE(other)){
                native_gui_internal_OuterRectToScreen(other,&outer);
                native_gui_desk_RedrawRects(window,&outer,&saved_outer,&old_client);
            }
        }
    for(int i=0;i<count;i++){
        if(GUI_WINDOW_WORD(window,extra_style)&8)
            for(volatile ZNode *node=native_gui_z_topmost.root;node;node=node->link){
                u32 other=node->window;if(other!=window&&DRAWABLE(other)){
                    native_gui_internal_OuterRectToScreen(other,&outer);native_gui_desk_ClientBoundsToScreen(other,&client);
                    native_gui_desk_RedrawWindow(other,&difference[i],&outer,&client);
                }
            }
        for(volatile ZNode *node=native_gui_z_normal.root;node;node=node->link){
            u32 other=node->window;if(other!=window&&DRAWABLE(other)){
                native_gui_internal_OuterRectToScreen(other,&outer);native_gui_desk_ClientBoundsToScreen(other,&client);
                native_gui_desk_RedrawWindow(other,&difference[i],&outer,&client);
            }
        }
        native_gui_IntersectRect(&desktop_damage,&difference[i],&native_gui_visible_desktop);
        native_gui_desktop_proc(0,0xe0,0,(u32)&desktop_damage);
    }
    while(native_gui_PeekPostMessage(&message,0,4,4,1)){}
}
