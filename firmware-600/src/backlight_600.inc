/* TSW600 native states, matching its firmware setter at 0x0200a2a0:
 * 0: F46.4=1, P2.3=1; 1: F46.4=0, P2.3=1; 2: F46.4=1, P2.3=0.
 * One image selects the board behavior using the early cached loader match.
 * Display/timeout adapters keep the 9288S GUI's boolean callers usable.
 */
#define LIGHT_TOGGLE 0x023800b2u
#define LIGHT_STATUS 0x02380768u

U light_level(U a,U b,U c,U d) {
    (void)a;(void)b;(void)c;(void)d;
    if(!is_tsw600())return (BYTE(0x000402d9)&8)?0:1;
    if(!(BYTE(0x000402d9)&8))return 2;
    return (BYTE(0x00300f46)&16)?0:1;
}
U light_set(U level,U b,U c,U d) {
    (void)b;(void)c;(void)d;
    level&=255;
    if(!is_tsw600()) {
        if(level)BYTE(0x000402d9)&=~8u;
        else BYTE(0x000402d9)|=8;
        return 0;
    }
    if(level==1) {
        BYTE(0x00300f46)&=~16u;BYTE(0x000402d9)|=8;
    } else {
        BYTE(0x00300f46)|=16;
        if(level)BYTE(0x000402d9)&=~8u;
        else BYTE(0x000402d9)|=8;
    }
    return 0;
}
U light_init(U a,U b,U c,U d) {
    (void)a;(void)b;(void)c;(void)d;
    if(!is_tsw600()) {
        BYTE(0x00300049)&=~8u;
        BYTE(0x000402da)|=8;BYTE(0x000402d9)|=8;
        S->light_saved=1;return 0;
    }
    BYTE(0x00300049)&=~8u;
    BYTE(0x000402da)|=8;BYTE(0x000402d9)|=8;
    BYTE(0x00300f46)|=16;BYTE(0x00300f47)|=16;
    BYTE(0x00300021)|=32;
    BYTE(0x00300049)=(BYTE(0x00300049)&~12u)|4;
    S->light_saved=1;
    return 0;
}
U light_get(U a,U b,U c,U d) {
    return light_level(a,b,c,d)!=0; /* original private getter is boolean */
}
static void light_notify(void) {
    FN(0x02038024)(WORD(0x02380668),0x839,0,0);
}
U light_display(U level,U b,U c,U d) {
    (void)b;(void)c;(void)d;
    if(!is_tsw600())level=level?1:0;
    /* Legacy GUI wake/on calls use 1; restore the last nonzero level. */
    if(level==1)level=S->light_saved==2?2:1;
    else if(level>2)return 0;
    if(level)S->light_saved=level;
    light_set(level,0,0,0);
    WORD(LIGHT_STATUS)=level;BYTE(LIGHT_TOGGLE)=level;
    light_notify();
    return 0;
}
U light_cycle(U a,U b,U c,U d) {
    U level=light_level(a,b,c,d);
    level=level<(is_tsw600()?2u:1u)?level+1:0;
    light_set(level,0,0,0);
    if(level)S->light_saved=level;
    WORD(LIGHT_STATUS)=level;BYTE(LIGHT_TOGGLE)=level;
    return level;
}
U light_cycle_notify(U a,U b,U c,U d) {
    U level=light_cycle(a,b,c,d);
    light_notify();return level;
}
U light_timeout(U a,U b,U c,U d) {
    U level=light_level(a,b,c,d);
    if(level)S->light_saved=level;
    light_set(0,0,0,0);
    WORD(LIGHT_STATUS)=0;BYTE(LIGHT_TOGGLE)=0;
    return 0;
}
