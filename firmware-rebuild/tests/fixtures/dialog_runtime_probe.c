/* Test-only GUI callback. Linked into isolated QEMU scratch RAM, never KNL. */
typedef unsigned word;
extern word native_gui_DefaultDialogProc(word,word,word,word);
extern word native_gui_PostMessage(word,word,word,word);
extern word native_gui_EndDialog(word,word);
extern word native_gui_GetFocusChild(word);
extern word native_gui_GetDlgCtrlID(word);
extern word native_gui_GetDlgDefPushButton(word);
#define STATE ((volatile word*)0x027e1800)
word dialog_runtime_probe(word window,word message,word wp,word lp)
{
    if(message==0x123){
        STATE[0]=window;STATE[1]=wp;STATE[2]=lp;
        /* Main-window host is common.next_sibling, unlike control.owner. */
        word owner=*(volatile word*)(window+208);
        STATE[3]=owner?*(volatile word*)(owner+36):0;
        if(STATE[15]==1)native_gui_PostMessage(window,0x10,1,0);
        else if(STATE[15]==2)native_gui_PostMessage(window,0x66,0,0);
        else if(STATE[15]==3){
            native_gui_PostMessage(window,0x10,0x6c,0);
            native_gui_PostMessage(window,0x7f01,0,0);
        }else{
            native_gui_PostMessage(window,0x143,0,0);
            native_gui_PostMessage(window,0x10,30,3);
            native_gui_PostMessage(window,0x7f00,0,0);
        }
        return 1;
    }
    if(message==0x143)STATE[4]++;
    if(message==0x11)STATE[5]=wp;
    if(message==0x120)STATE[7]=wp;
    if(message==0x66)STATE[8]++;
    if(message==0x7f01){
        STATE[9]=native_gui_GetDlgCtrlID(native_gui_GetFocusChild(window));
        STATE[10]=native_gui_GetDlgCtrlID(native_gui_GetDlgDefPushButton(window));
        STATE[6]=native_gui_EndDialog(window,7);return 0;
    }
    if(message==0x7f00){STATE[6]=native_gui_EndDialog(window,7);return 0;}
    return native_gui_DefaultDialogProc(window,message,wp,lp);
}
