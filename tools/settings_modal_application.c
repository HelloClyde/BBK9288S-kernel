/* PARENT_APPLICATION */
/* Application-driven Settings modal input. All actions use ordinary SDK
 * calls from the real queue OnIdle callback; no CPU/frame restoration. */
int native_settings_MainProc(int,int,unsigned,unsigned);
int native_settings_OptionsProc(int,int,unsigned,unsigned);
static void settings_modal_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{
    U h=native_gui_GetActiveWindow();++state[3];state[4]=h;
    state[5]=(U)queue;state[6]=(U)is_return;
    if(!h)return;
    U callback=*(volatile U*)(h+116);
    if(state[3]>64){state[8]=0xbad;native_gui_PostMessage((int)h,0x66,0,0);return;}
    if(callback==(U)native_gui_messagebox_Proc){
        ++state[15];native_gui_PostMessage((int)h,0x11,state[2]==6?'y':'n',0);
    }else if(callback==(U)native_settings_OptionsProc){
        if(state[12]&&!state[14]){
            state[14]=1;
            U slider=*(volatile U*)0x238f14c;
            if(slider)native_gui_SendMessage((int)*(volatile U*)slider,0x10,106,0);
        }
        native_gui_PostMessage((int)h,0x66,0,0);
    }else if(callback==(U)native_settings_MainProc){
        if(state[10]==1&&!state[13]){
            state[13]=1;
            U list=*(volatile U*)0x22f8574;
            native_gui_SendMessage((int)list,0xf19e,state[11],0);
            native_gui_PostMessage((int)h,0x120,7u<<16,0);
        }else native_gui_PostMessage((int)h,0x66,0,0);
    }else{
        /* A real unexpected active window is diagnosed rather than replacing
         * a modal return. This ordinary message only keeps the queue bounded. */
        state[8]=0xbad2;native_gui_PostMessage((int)state[0],0x7fc,0,0);
    }
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&settings_modal_idle),T_MSG_IdleHandler),"actual SDK modal OnIdle");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_settings_MainProc),T_GUI_WndProc),"actual SDK main WndProc");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_settings_OptionsProc),T_GUI_WndProc),"actual SDK options WndProc");
__attribute__((used,noinline)) void settings_modal_install(void)
{((T_MSG_pMsgQueue)0x2293138)->OnIdle=settings_modal_idle;}
