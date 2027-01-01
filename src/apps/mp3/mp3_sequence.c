/* SPDX-License-Identifier: Apache-2.0
 * Track selection logic. Original mode table 0223405C selects sequential,
 * random, repeat-one, repeat-all and preview behavior respectively. */
#include "native_mp3_commands.h"
#include "rtc_driver_abi.h"

RM_FN(native_mp3_RandomIndex)
int native_mp3_RandomIndex(int count)
{
    _Alignas(4) time_settings_rtc_time time;
    native_rtc_GetCurrDateTime(&time,0);
    native_runtime_SeedRandom(time.minute*60u+time.second);
    return (int)native_runtime_signed_remainder(native_runtime_Random(),(unsigned)count);
}

static int random_track(mp3_node volatile *current)
{
    int count=native_mp3_CountNodes(MP3_MEDIA->head);
    unsigned index=native_mp3_RandomIndex(count);
    mp3_node node=native_mp3_NodeAt(MP3_MEDIA->head,index);
    if((int)node<0)return (int)node;
    mp3_context c=MP3_MEDIA;
    if(node==c->current){
        if(!node->link8){
            node=c->head;
            index=0;
        }else{
            node=node->link8;
            ++index;
        }
    }
    if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9]))))native_gui_SendMessage(MP3_UI->list,0xf186,index,0);
    *current=node;
    return node && !node->eligible ? -11 : 0;
}

RM_FN(native_mp3_ChooseTrack)
int native_mp3_ChooseTrack(mp3_node head,mp3_node volatile *current)
{
    mp3_node node=*current;
    if(!node)node=head;
    if(!head)return -1;
    unsigned direction=MP3_DIRECTION;
    int result=0;
    if(direction==1 || direction==2 || direction==0 || direction==3){
        MP3_DIRECTION=0;
        unsigned mode=MP3_MEDIA->playback_mode;
        if(mode==1)return random_track(current);
        if(direction==2){
            mp3_node start=node;
            node=node->link12 ? node->link12 : MP3_MEDIA->tail;
            while(node!=start && node->eligible!=1){
                node=node->link12;
                if(!node)node=MP3_MEDIA->tail;
            }
            if(node==start && node->eligible!=1)result=-11;
        }else if(direction==1 || mode==3){
            mp3_node start=node;
            if(!node->link8)node=head;
            else{
                node=node->link8;
                if(direction==1){
                    mp3_context c=MP3_MEDIA;
                    if(c->playback_mode==4 && !node->link8)c->playback_mode=0;
                }
            }
            while(node!=start && node->eligible!=1){
                node=node->link8;
                if(!node)node=head;
            }
            if(node==start && node->eligible!=1)result=-11;
        }else if(mode==2){
            return node->eligible==1 ? 0 : -11;
        }else if(!mode || mode==4){
            result=-11;
            for(;;){
                mp3_node next=node->link8;
                if(!next){
                    if(mode==4)MP3_MEDIA->playback_mode=0;
                    break;
                }
                node=next;
                if(node->eligible==1){
                    result=0;
                    if(mode==4 && !node->link8)MP3_MEDIA->playback_mode=0;
                    break;
                }
            }
        }
    }
    if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[9])))){
        int index=native_mp3_PositionOf(MP3_MEDIA->head,node);
        if(index>=0)native_gui_SendMessage(MP3_UI->list,0xf186,index,0);
    }
    *current=node;
    return result;
}
