/* Private original dictionary contracts; no generic erased CALL storage. */
#ifndef NATIVE_DICTIONARY_SERVICES_H
#define NATIVE_DICTIONARY_SERVICES_H
#include "native_dictionary_apps.h"
#include "native_dictionary_methods.h"
void native_dictionary_ResetViewState(void);
void native_dictionary_ReleaseViewBuffer(void);
int native_dictionary_ErrorMessage(const char *);
void native_dictionary_FillBackground(int,int,int,int,int,unsigned);
void native_dictionary_ReadConfig(int);
void native_dictionary_CloseConfig(void);
void native_dictionary_Reset(void);
int native_dictionary_ReleaseBuffers(void);
void native_dictionary_ReleaseView(void);
void native_dictionary_Cleanup(int);
int native_dictionary_SearchInitialize(void);
/* Still unrecovered ordinary provider, independently recorded as a boundary. */
int dictionary_backend_OpenExternalSource(const char *,unsigned char);
#endif
