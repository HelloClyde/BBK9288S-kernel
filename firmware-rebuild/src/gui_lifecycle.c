/* SPDX-License-Identifier: Apache-2.0
 * Original six-stage GUI initialization and ordered teardown. */
#include "gui_lifecycle_internal.h"

LIFE_FN(native_gui_InitGUI)
unsigned native_gui_InitGUI(void)
{
    unsigned failed=1;const char *message;
    if(!native_gui_gal_InitOutput()){message=(const char*)0x20cf4b4;goto error;}
    ++failed;
    if(!native_gui_internal_InitDCSystem()){message=(const char*)0x20cf4d8;goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitElementColors()){message=(const char*)0x20cf4f8;goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitResources()){message=(const char*)0x20cf528;goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitTimers()){message=(const char*)0x20cf548;goto error;}
    ++failed;
    if(!native_gui_lifecycle_InitInput()){message=(const char*)0x20cf564;goto error;}
    ((volatile native_gui_queue_fields*)0x2293138)->wait_proc=native_gui_lifecycle_AcquireEvents;
    return 0;
error:
    native_gui_lifecycle_Printf(message);return failed;
}

LIFE_FN(native_gui_lifecycle_InitResources)
unsigned native_gui_lifecycle_InitResources(void)
{
    const char *message;
    if(!native_gui_lifecycle_InitGDIResources()){message=(const char*)0x20cf3d0;goto error;}
    if(!native_gui_caption_pool_init()){message=(const char*)0x20cf3fc;goto error;}
    if(!native_gui_lifecycle_InitMenuPools()){message=(const char*)0x20cf42c;goto error;}
    if(!native_gui_class_family_init()){message=(const char*)0x20cf448;goto error;}
    if(!native_gui_lifecycle_InitDesktop()){message=(const char*)0x20cf468;goto error;}
    if(!native_gui_lifecycle_InitNotifyHeap()){message=(const char*)0x20cf480;goto error;}
    if(!native_gui_internal_InitQueue(0x2293138,0)){message=(const char*)0x20cf49c;goto error;}
    return 1;
error:
    native_gui_lifecycle_Printf(message);return 0;
}

LIFE_FN(native_gui_TerminateGUI)
void native_gui_TerminateGUI(void)
{
    native_gui_SendMessage(0,0xd2,0,0);
    native_gui_lifecycle_TerminateInput();
    (void)native_gui_lifecycle_TerminateTimers();
    (void)native_gui_internal_CleanupQueue(0x2293138);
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
        native_gui_lifecycle_Printf((const char*)0x209a324,(const char*)0x209a328);return 1;
    }
    if(!native_gui_font_InitRawFonts()){
        native_gui_lifecycle_Printf((const char*)0x209a324,(const char*)0x209a358);return 1;
    }
    if(!native_gui_lifecycle_InitVBF())
        native_gui_lifecycle_Printf((const char*)0x209a324,(const char*)0x209a380);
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
