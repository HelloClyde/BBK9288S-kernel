/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_VOLUME_H
#define NATIVE_AUDIO_VOLUME_H
/* Audio.h: AudioDriverSetVolume(int), with the SDK void return contract. */
void native_audio_DriverSetVolume(int);
/* Private word-valued register queue, not a physical codec I/O boundary. */
unsigned native_audio_QueueRegister(unsigned,unsigned);
#endif
