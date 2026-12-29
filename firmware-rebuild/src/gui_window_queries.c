/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_hook_calls.h"
#include "native_gui_window_calls.h"
#include "native_gui_class_records.h"
#include "native_gui_caret.h"
#include "native_window_fields.h"
#include "native_desktop_ime.h"
#include "native_button_progress_protocol.h"
#include "native_gui_mapping.h"
#include "native_gui_caret_dialog.h"
#include "native_runtime.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a,o) (*(volatile unsigned *)((unsigned)(a)+(o)))
#define HALF(a,o) (*(volatile short *)((unsigned)(a)+(o)))
unsigned native_gui_internal_CheckedMainWindow(unsigned);
/* Shared desktop and modal dialog storage. Their owners supply the two fixed NOLOAD sections. */
extern volatile unsigned native_gui_desk_host_root;
extern void (*volatile native_gui_idle_proc)(void);
_Static_assert(sizeof(native_gui_desk_host_root)==4 && sizeof(native_gui_idle_proc)==4,"GUI state words");

static inline int class_window(int window)
{
    return window && HALF(window,offsetof(struct NativeWindowFields,tag))==DESKTOP_WINDOW_TAG && HALF(window,offsetof(struct NativeWindowFields,kind))==DESKTOP_CONTROL_KIND;
}

FN(native_gui_GetWindowClassAdditionalData)
unsigned native_gui_GetWindowClassAdditionalData(int window)
{
    return class_window(window) ? WORD(WORD(window,offsetof(struct NativeWindowFields,link.control.class_record)),offsetof(native_gui_class_record,additional_data)) : 0;
}

FN(native_gui_SetWindowClassAdditionalData)
unsigned native_gui_SetWindowClassAdditionalData(int window,unsigned value)
{
    if (!class_window(window)) return 0;
    unsigned cls=WORD(window,offsetof(struct NativeWindowFields,link.control.class_record)),old=WORD(cls,offsetof(native_gui_class_record,additional_data));
    WORD(cls,offsetof(native_gui_class_record,additional_data))=value;
    return old;
}

FN(native_gui_GetFirstHosted)
int native_gui_GetFirstHosted(int window)
{
    if (!window) {
        unsigned first=native_gui_desk_host_root;
        return first ? (int)first : -1;
    }
    unsigned main=native_gui_internal_CheckedMainWindow((unsigned)window);
    return main ? (int)WORD(main,offsetof(struct NativeWindowFields,link.main.first_hosted)) : -1;
}

FN(native_gui_GetNextHosted)
int native_gui_GetNextHosted(int host,int child)
{
    unsigned main=native_gui_internal_CheckedMainWindow((unsigned)host);
    if (!main || WORD(child,offsetof(struct NativeWindowFields,link.main.host))!=main) return -1;
    return (int)WORD(child,offsetof(struct NativeWindowFields,link.main.next_hosted));
}

FN(native_gui_ScreenToWindow)
void native_gui_ScreenToWindow(int window,int *x,int *y)
{
    if (!window || HALF(window,offsetof(struct NativeWindowFields,tag))!=DESKTOP_WINDOW_TAG) return;
    do {
        *x=(int)((unsigned)*x-WORD(window,offsetof(struct NativeWindowFields,outer.left)));
        *y=(int)((unsigned)*y-WORD(window,offsetof(struct NativeWindowFields,outer.top)));
        window=(int)WORD(window,offsetof(struct NativeWindowFields,parent));
    } while (window);
}

FN(native_gui_GetCaretBlinkTime)
unsigned native_gui_GetCaretBlinkTime(int window)
{
    unsigned caret=WORD(window,offsetof(struct NativeWindowFields,auxiliary.caret));
    return caret ? WORD(caret,offsetof(NativeCaret,blink_interval)) : 0;
}

FN(native_gui_GetCaretPos)
unsigned native_gui_GetCaretPos(int window,T_GUI_Point *out)
{
    unsigned caret=WORD(window,offsetof(struct NativeWindowFields,auxiliary.caret));
    if (!caret) return 0;
    out->x=(int)WORD(caret,offsetof(NativeCaret,x));
    out->y=(int)WORD(WORD(window,offsetof(struct NativeWindowFields,auxiliary.caret)),offsetof(NativeCaret,y));
    return 1;
}

FN(native_gui_RegisterIMEWindow)
int native_gui_RegisterIMEWindow(int value)
{
    return native_gui_SendMessage(0,DESK_MSG_IME_REGISTER,(unsigned)value,0);
}

FN(native_gui_UnregisterIMEWindow)
int native_gui_UnregisterIMEWindow(int value)
{
    return native_gui_SendMessage(0,DESK_MSG_IME_UNREGISTER,(unsigned)value,0);
}

FN(native_gui_GetIMEStatus)
int native_gui_GetIMEStatus(int value)
{
    return native_gui_SendMessage(0,DESK_MSG_IME_GETSTATUS,(unsigned)value,0);
}

FN(native_gui_SetIMEStatus)
int native_gui_SetIMEStatus(int code,int value)
{
    return native_gui_SendMessage(0,DESK_MSG_IME_SETSTATUS,(unsigned)code,(unsigned)value);
}

FN(native_gui_RegisterKeyMsgHook)
int native_gui_RegisterKeyMsgHook(int window,native_proc4 hook)
{
    return native_gui_SendMessage(0,DESK_MSG_REGISTERKEYHOOK,(unsigned)window,(unsigned)hook);
}

FN(native_gui_GetWindowTextLength)
int native_gui_GetWindowTextLength(int window)
{
    return native_gui_SendMessage(window,DEFAULT_MSG_GETTEXTLENGTH,0,0);
}

FN(native_gui_GetDlgItemText)
int native_gui_GetDlgItemText(int dialog,int id,signed char *text,int capacity)
{
    unsigned item=native_gui_GetDlgItem(dialog,id);
    return item ? native_gui_SendMessage(item,DEFAULT_MSG_GETTEXT,capacity,(unsigned)text) : 0;
}

FN(native_gui_GetDlgItemText2)
signed char * native_gui_GetDlgItemText2(int dialog,int id,int *length)
{
    int n=native_gui_SendDlgItemMessage(dialog,id,DEFAULT_MSG_GETTEXTLENGTH,0,0);
    unsigned text=0;
    if (n>0) {
        text=native_runtime_malloc((unsigned)n+1);
        if (!text) return 0;
        native_gui_SendDlgItemMessage(dialog,id,DEFAULT_MSG_GETTEXT,n,text);
    }
    if (length) *length=n;
    return (signed char *)text;
}

FN(native_gui_SetDlgItemText)
unsigned native_gui_SetDlgItemText(int dialog,int id,const signed char *text)
{
    unsigned item=native_gui_GetDlgItem(dialog,id);
    return item && !native_gui_SendMessage(item,DEFAULT_MSG_SETTEXT,0,(unsigned)text);
}

FN(native_gui_CheckRadioButton)
void native_gui_CheckRadioButton(int dialog,int first,int last,int selected)
{
    /* The stock button handles radio group exclusion. */
    (void)first;
    (void)last;
    unsigned item=native_gui_GetDlgItem(dialog,selected);
    if (item) native_gui_SendMessage(item,BBK_MSG_BTN_SETCHECK,BBK_STA_BTN_CHECKED,0);
}

FN(native_gui_IsDlgButtonChecked)
int native_gui_IsDlgButtonChecked(int dialog,int id)
{
    unsigned item=native_gui_GetDlgItem(dialog,id);
    return item ? native_gui_SendMessage(item,BBK_MSG_BTN_GETCHECK,0,0) : -1;
}

FN(native_gui_RegisterDialogFunc)
int native_gui_RegisterDialogFunc(void (*callback)(void))
{
    if (native_gui_idle_proc) return -1;
    if (callback) native_gui_idle_proc=callback;
    return 0;
}

FN(native_gui_UnRegisterDialogFunc)
void native_gui_UnRegisterDialogFunc(void)
{
    native_gui_idle_proc=0;
}

