/* SPDX-License-Identifier: Apache-2.0
 * Original user file, 40-byte header + 44-byte login + 36-byte records.
 * Preserve the original short-read and seek handling. Paths supplied by
 * the firmware fit its 1024-byte local buffer. */
#include "resource_manager_abi.h"
#include "native_user_provider_abi.h"
#define USER_FILE ((const char*)0x221d144u)
#define LOGIN 0x22f8b74u
#define CURRENT_ROLE RM_W(LOGIN+8u)
#define USER_COUNT RM_W(LOGIN+40u)

RM_FN(native_user_EnsureDirectory)
int native_user_EnsureDirectory(const char *path)
{
    char prefix[1024];
    if (!path || !*path) return -1;
    if (!native_fs_access(path,0)) return 0;
    unsigned separator=native_runtime_strchr((unsigned)path,92);
    if (!separator) return -1;
    do {
        separator=native_runtime_strchr(separator+1,92);
        unsigned n=separator ? separator-(unsigned)path : native_runtime_strlen((unsigned)path);
        native_runtime_memcpy((unsigned)prefix,(unsigned)path,n);
        prefix[n]=0;
        int access=native_fs_access(prefix,0);
        if (access==-2 || (access==-1 && native_fs_mkdir(prefix)==-1)) return -2;
    } while (separator);
    return 0;
}

RM_FN(native_user_PathStatus)
int native_user_PathStatus(const char *path)
{
    return native_fs_access(path,0) ? -1 : 0;
}

RM_FN(native_user_CreateFile)
int native_user_CreateFile(int preserve)
{
    struct diskfree_t space;
    if (native_fs_get_free(0,&space)==-1) return -3;
    if (space.avail_clusters*space.sectors_per_cluster*space.bytes_per_sector<=0x7fffu) {
        if (preserve==1) RM_MESSAGE_BOX(native_gui_GetActiveWindow(),0x221d128u,0x221d138u,0x100000);
        return -3;
    }
    char path[1024];
    native_runtime_strcpy((unsigned)path,(unsigned)USER_FILE);
    struct u_FAT_FILE *file=native_fs_fopen(path,(const char *)0x221d160u);
    if (!file) return -3;
    native_user_file_header header;
    resource_login_info login;
    native_runtime_memset((unsigned)&header,0,sizeof header);
    native_runtime_strcpy((unsigned)header.name,0x221d164u);
    native_runtime_strcpy((unsigned)header.version,0x221d16cu);
    header.records_offset=sizeof(native_user_file_prefix);
    /* The two original callers' modes are reset (0) and preserve (1). */
    if (preserve==1 && CURRENT_ROLE) {
        header.count=1;
        USER_COUNT=1;
        native_runtime_memcpy((unsigned)&login,LOGIN,sizeof login);
    } else if (!preserve || preserve==1) {
        header.count=0;
        native_runtime_memset((unsigned)&login,0,sizeof login);
    }
    int ok=(long)native_fs_fwrite(&header,sizeof header,1,file)>0 &&
           (long)native_fs_fwrite(&login,sizeof login,1,file)>0;
    if (ok && preserve==1 && CURRENT_ROLE)
        ok=(long)native_fs_fwrite((const void *)(LOGIN+4),36,1,file)>0;
    native_fs_fclose(file);
    return ok ? 0 : -3;
}

RM_FN(native_user_CheckHeader)
int native_user_CheckHeader(void)
{
    if (native_user_PathStatus(USER_FILE)==-1) return -4;
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d178u);
    if (!file) return -3;
    native_user_file_header header;
    native_fs_fread(&header,sizeof header,1,file);
    int mismatch=native_runtime_strcmp((unsigned)header.version,0x221d16cu);
    native_fs_fclose(file);
    return mismatch ? -5 : 0;
}

RM_FN(native_user_WriteLogin)
int native_user_WriteLogin(const resource_login_info *login)
{
    int status=native_user_CheckHeader();
    if (status==-3) return -3;
    if (status) {
        status=native_user_CreateFile(1);
        if (status==-3) return -3;
        if (status) return -1;
        if (!CURRENT_ROLE) return 0;
    }
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d17cu);
    if (!file) return -3;
    native_fs_fseek(file,40,0);
    long result=(long)native_fs_fwrite(login,44,1,file);
    native_fs_fclose(file);
    return result>0 ? 0 : -3;
}

RM_FN(native_user_ReadRecord)
int native_user_ReadRecord(void *record,unsigned index)
{
    int status=native_user_CheckHeader();
    if (status==-3) return -3;
    if (status) {
        status=native_user_CreateFile(1);
        if (status==-3) return -3;
        if (status) return -1;
    }
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d17cu);
    if (!file) return -3;
    native_fs_fseek(file,(long)(84+36*index),0);
    long result=(long)native_fs_fread(record,36,1,file);
    native_fs_fclose(file);
    return result>0 ? 0 : -3;
}

static inline int ensure_file(void)
{
    int status=native_user_CheckHeader();
    if (!status || status==-3) return status;
    status=native_user_CreateFile(1);
    return status==-3 ? -3 : status ? -1 : 0;
}

RM_FN(native_user_StoreRecord)
int native_user_StoreRecord(void *data)
{
    native_user_row *record=data;
    int status=ensure_file();
    if (status) return status;
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d17cu);
    if (!file) return -3;
    native_user_file_header header;
    status=-3;
    if (native_fs_fread(&header,sizeof header,1,file)==1) {
        int append=record->index==0xffffu;
        unsigned position=append ? header.count : record->index;
        native_fs_fseek(file,(long)(header.records_offset+36*position),0);
        if (append) record->index=header.count;
        if (native_fs_fwrite(record,sizeof *record,1,file)==1) {
            if (append) ++header.count;
            native_fs_fseek(file,0,0);
            /* The stock writer does not propagate the header write result. */
            native_fs_fwrite(&header,sizeof header,1,file);
            status=0;
        }
    }
    native_fs_fclose(file);
    return status;
}

/* The user list supplies ten indices followed by its byte count. */
RM_FN(native_user_ReorderRecords)
int native_user_ReorderRecords(const volatile unsigned char *order)
{
    native_user_row records[10];
    native_runtime_memset((unsigned)records,0,sizeof records);
    int status=ensure_file();
    if (status) return status;
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d17cu);
    if (!file) return -3;
    native_user_file_header header;
    status=-3;
    if (native_fs_fread(&header,sizeof header,1,file)!=1) goto done;
    native_fs_fseek(file,(long)header.records_offset,0);
    for (unsigned char i=0;i<order[10];++i) {
        native_fs_fseek(file,(long)(header.records_offset+36u*order[i]),0);
        native_fs_fread(&records[i],sizeof(native_user_row),1,file);
        records[i].index=i;
    }
    native_fs_fseek(file,(long)header.records_offset,0);
    if ((long)native_fs_fwrite(records,sizeof records,1,file)<=0) goto done;
    if (RM_W(LOGIN+4u)==order[0]) RM_W(LOGIN+4u)=0;
    header.count=order[10];
    USER_COUNT=order[10];
    native_fs_fseek(file,0,0);
    if ((long)native_fs_fwrite(&header,sizeof header,1,file)>0) status=0;
done:
    native_fs_fclose(file);
    return status;
}

/* Both lookups read one 36-byte row at a time, using the file's own offset.
 * Only the two-field lookup exports a complete matching record. */
static inline int search_records(const char *name,const char *password,native_user_row *out,int both)
{
    int status=ensure_file();
    if (status) return status;
    struct u_FAT_FILE *file=native_fs_fopen(USER_FILE,(const char *)0x221d178u);
    if (!file) return -3;
    native_user_file_header header;
    native_user_row record;
    status=-3;
    if ((long)native_fs_fread(&header,sizeof header,1,file)>0) {
        native_fs_fseek(file,(long)header.records_offset,0);
        status=-6;
        for (unsigned i=0;i<header.count;++i) {
            native_fs_fread(&record,1,sizeof record,file);
            if (native_runtime_strcmp((unsigned)name,(unsigned)record.name)) continue;
            if (both) {
                status=-8;
                if (native_runtime_strcmp((unsigned)password,(unsigned)record.password)) continue;
                native_runtime_memcpy((unsigned)out,(unsigned)&record,sizeof record);
            }
            status=0;
            break;
        }
    }
    native_fs_fclose(file);
    return status;
}

RM_FN(native_user_MatchRecord)
int native_user_MatchRecord(const char *name,const char *password,void *out)
{
    return search_records(name,password,out,1);
}

RM_FN(native_user_FindName)
int native_user_FindName(const char *name)
{
    return search_records(name,0,0,0);
}

/*
 * C reconstruction of the former external.o entry at section offset +0x992.
 * After the recovery window has verified the rescue code, it clears the
 * administrator password and returns the modified record to the caller.
 *
 * The stock implementation deliberately keeps several unusual behaviours:
 *   - it clears only the first 12 of the 16 password bytes;
 *   - it seeks to the header's records_offset before scanning 36-byte rows;
 *   - it does not check the per-row read, the final seek or the final write;
 *   - any CheckHeader failure is masked to -4;
 *   - if a role==1 record is found it returns 0 even if the write failed.
 */
int native_user_ApplyRecovery(void *row)
{
    int status = native_user_CheckHeader();
    if (status)
        return -4;

    struct u_FAT_FILE *file = native_fs_fopen(
        USER_FILE, (const char *)0x221d178u);
    if (!file)
        return -1;

    native_user_file_header header;
    if ((long)native_fs_fread(&header, sizeof header, 1u, file) <= 0) {
        native_fs_fclose(file);
        return -3;
    }

    unsigned records_offset = header.records_offset;
    unsigned count = header.count;
    native_user_row record;

    /* Skip the login snapshot between the 40-byte header and the records. */
    native_fs_fseek(file, (long)records_offset, 0);

    for (unsigned i = 0; i < count; ++i) {
        /* The stock implementation does not test this read. */
        (void)native_fs_fread(&record, 1u, sizeof record, file);

        if (record.role == 1u) {
            /* 12 bytes, not sizeof(record.password) (16), is intentional. */
            native_runtime_memset((native_addr32)&record.password, 0u, 12u);
            native_runtime_memcpy((native_addr32)row,
                                  (native_addr32)&record, sizeof record);

            native_fs_fseek(file,
                (long)(records_offset + sizeof record * i), 0);
            (void)native_fs_fwrite(&record, sizeof record, 1u, file);
            native_fs_fclose(file);
            return 0;
        }
    }

    native_fs_fclose(file);
    return -1;
}
