/* Real executable C payload used by the factory loader, not a result stub. */
__attribute__((used,section(".app_entry"))) int app_entry(int argument)
{
 volatile unsigned *log=(volatile unsigned*)0x26d3000;
 log[0]=(unsigned)argument;log[1]=*(volatile unsigned*)0x22e2f50;
 log[2]=*(volatile unsigned*)0x22e2f98;log[3]=log[3]+1u;
 return (int)((unsigned)argument^0x5a827137u);
}
