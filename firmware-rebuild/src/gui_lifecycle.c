/* SPDX-License-Identifier: Apache-2.0
 * Original six-stage GUI initialization and ordered teardown. */
#include "native_gui_core_resources.h"
#include "gui_lifecycle_internal.h"

LIFE_FN(native_gui_InitGUI)
unsigned native_gui_InitGUI(void)
{
    unsigned failed=1;const char *message;
    if(!native_gui_gal_InitOutput()){message=(const char*)GUI_STARTUP_TEXT(engine);goto error;}
    ++failed;
    if(!native_gui_internal_InitDCSystem()){message=(const char*)GUI_STARTUP_TEXT(screen_dc);goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitElementColors()){message=(const char*)GUI_STARTUP_TEXT(colors);goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitResources()){message=(const char*)GUI_STARTUP_TEXT(resources);goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitTimers()){message=(const char*)GUI_STARTUP_TEXT(timer);goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitInput()){message=(const char*)GUI_STARTUP_TEXT(event);goto error;}
    native_gui_desktop_queue.wait_proc=native_gui_lifecycle_AcquireEvents;
    return 0;
error:
    native_runtime_printf(message);return failed;
}

LIFE_FN(native_gui_lifecycle_InitResources)
unsigned native_gui_lifecycle_InitResources(void)
{
    const char *message;
    if(!native_gui_lifecycle_InitGDIResources()){message=(const char*)GUI_STARTUP_TEXT(graphics);goto error;}
    if(!native_gui_caption_pool_init()){message=(const char*)GUI_STARTUP_TEXT(string_heap);goto error;}
    if(!native_gui_lifecycle_InitMenuPools()){message=(const char*)GUI_STARTUP_TEXT(menu);goto error;}
    if(!native_gui_class_family_init()){message=(const char*)GUI_STARTUP_TEXT(control);goto error;}
    if(!native_gui_lifecycle_InitDesktop()){message=(const char*)GUI_STARTUP_TEXT(desktop);goto error;}
    if(!native_gui_lifecycle_InitNotifyHeap()){message=(const char*)GUI_STARTUP_TEXT(free_queue);goto error;}
    if(!native_gui_internal_InitQueue((unsigned)&native_gui_desktop_queue,0)){message=(const char*)GUI_STARTUP_TEXT(message_queue);goto error;}
    return 1;
error:
    native_runtime_printf(message);return 0;
}

LIFE_FN(native_gui_TerminateGUI)
void native_gui_TerminateGUI(void)
{
    native_gui_SendMessage(0,0xd2,0,0);
    native_gui_lifecycle_TerminateInput();
    (void)native_gui_lifecycle_TerminateTimers();
    (void)native_gui_internal_CleanupQueue((unsigned)&native_gui_desktop_queue);
    native_gui_lifecycle_TerminateNotifyHeap();
    native_gui_lifecycle_TerminateDesktopHeaps();
    (void)native_gui_class_family_terminate();
    native_gui_lifecycle_TerminateMenuPools();
    native_gui_caption_pool_terminate();
    native_gui_lifecycle_TerminateGDIResources();
    native_gui_internal_DestroyDCSystem();
}

LIFE_FN(native_gui_lifecycle_InitGDIResources)
unsigned native_gui_lifecycle_InitGDIResources(void)
{
    /* The factory's delayed JREQ paths return one even after a failure. */
    if(!native_gui_lifecycle_InitGlyphBuffer()){
        native_runtime_printf((const char*)GUI_DRAW_DATA(format),(const char*)GUI_DRAW_DATA(bitmap_error));return 1;
    }
    if(!native_gui_font_InitRawFonts()){
        native_runtime_printf((const char*)GUI_DRAW_DATA(format),(const char*)GUI_DRAW_DATA(font_error));return 1;
    }
    if(!native_gui_lifecycle_InitVBF())
        native_runtime_printf((const char*)GUI_DRAW_DATA(format),(const char*)GUI_DRAW_DATA(incore_error));
    return 1;
}

LIFE_FN(native_gui_lifecycle_TerminateGDIResources)
void native_gui_lifecycle_TerminateGDIResources(void)
{
    native_gui_lifecycle_TerminateVBF();
    native_gui_lifecycle_TerminateRawFonts();
    native_gui_lifecycle_ResetFontRegistry();
    native_gui_lifecycle_TerminateGlyphBuffer();
}

LIFE_FN(native_gui_lifecycle_InitGlyphBuffer)
unsigned native_gui_lifecycle_InitGlyphBuffer(void){return 1;}
LIFE_FN(native_gui_lifecycle_TerminateGlyphBuffer)
void native_gui_lifecycle_TerminateGlyphBuffer(void){native_gui_lifecycle_TextBackendNoop();}
LIFE_FN(native_gui_lifecycle_TextBackendNoop)
void native_gui_lifecycle_TextBackendNoop(void){}
