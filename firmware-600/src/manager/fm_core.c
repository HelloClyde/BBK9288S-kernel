/* SPDX-License-Identifier: Apache-2.0; incremental, platform-independent FM. */
#include "fm_core.h"
const unsigned fm_core_layout[]={sizeof(fm_job),__builtin_offsetof(fm_job,state),__builtin_offsetof(fm_job,error),__builtin_offsetof(fm_job,files),__builtin_offsetof(fm_job,dirs),__builtin_offsetof(fm_job,bytes),__builtin_offsetof(fm_job,frames),sizeof(fm_frame)};
static void clear(void*p,unsigned n){unsigned char*b=p;while(n--)*b++=0;}
static unsigned length(const char*s){unsigned n=0;while(s&&s[n])n++;return n;}
static int copy(char*d,const char*s){unsigned n=length(s),i;if(n>=FM_PATH)return 0;for(i=0;i<=n;i++)d[i]=s[i];return 1;}
static unsigned lower(unsigned c){return c>='A'&&c<='Z'?c+32:c;}
static unsigned character(const unsigned char*s){return *s>=0x81&&*s<=0xfe&&s[1]>=0x40&&s[1]<=0xfe&&s[1]!=0x7f?2u:1u;}
int fm_name_valid(const char*s){
 const unsigned char*p=(const unsigned char*)s;unsigned n=0,k;
 if(!s||!s[0]||(s[0]=='.'&&(!s[1]||(s[1]=='.'&&!s[2]))))return 0;
 while(*p){k=character(p);if(k==2){p+=2;n+=2;continue;}
  if(*p<32||*p>=127||*p=='\\'||*p=='/'||*p==':'||*p=='*'||*p=='?'||*p=='"'||*p=='<'||*p=='>'||*p=='|')return 0;
  p++;n++;if(n>=FM_PATH)return 0;
 }
 return n&&n<FM_PATH&&s[n-1]!=' '&&s[n-1]!='.';
}
const char *fm_leaf(const char*s){const unsigned char*p=(const unsigned char*)s;const char*last=s;while(*p){if(*p=='\\'){last=(const char*)p+1;p++;}else p+=character(p);}return last;}
int fm_path_valid(const char*s){
 const unsigned char*p;char component[FM_PATH];unsigned n=0,k,total=length(s);
 if(total<3||total>=FM_PATH||lower((unsigned char)s[0])<'a'||lower((unsigned char)s[0])>'b'||s[1]!=':'||s[2]!='\\')return 0;
 p=(const unsigned char*)s+3;
 while(*p){if(*p=='\\'){if(!n)return 0;component[n]=0;if(!fm_name_valid(component))return 0;n=0;p++;if(!*p)return 0;}
  else{k=character(p);if(n+k>=FM_PATH)return 0;while(k--)component[n++]=(char)*p++;}}
 component[n]=0;return !n||fm_name_valid(component);
}
static int prefix(const char*a,const char*b){
 const unsigned char*x=(const unsigned char*)a,*y=(const unsigned char*)b;unsigned k;
 while(*y){k=character(y);if(character(x)!=k)return 0;if(k==2){if(x[0]!=y[0]||x[1]!=y[1])return 0;}else if(lower(*x)!=lower(*y))return 0;x+=k;y+=k;}return (int)(x-(const unsigned char*)a);
}
int fm_equal(const char*a,const char*b){int n=prefix(a,b);return n>0&&!a[n];}
int fm_inside(const char*a,const char*b){int n=prefix(a,b);return n>0&&(a[n]=='\\'||(n==3&&b[2]=='\\'&&a[n]));}
int fm_join(char*out,const char*directory,const char*name){
 unsigned n=length(directory),m=length(name),i,sep=n>3;
 if(!fm_path_valid(directory)||!fm_name_valid(name)||n+sep+m>=FM_PATH)return 0;
 /* out may alias directory. */
 for(i=0;i<n;i++){out[i]=directory[i];}
 if(sep)out[n++]='\\';
 for(i=0;i<=m;i++){out[n+i]=name[i];}
 return 1;
}
int fm_parent(char*p){const char*leaf=fm_leaf(p);unsigned n=(unsigned)(leaf-p);if(n<=3){p[3]=0;return 0;}p[n-1]=0;return 1;}
/* Literal substring by default; ASCII '*'/'?' activate wildcard matching.
 * Match only complete GBK characters, never a trail byte as punctuation. */
static int wildcard(const unsigned char*s,const unsigned char*p){
 const unsigned char*star=0,*retry=0;unsigned k,j;
 while(*s){if(*p=='*'){star=++p;retry=s;continue;}k=character(s);j=character(p);
  if(*p=='?'||(k==j&&((k==1&&lower(*s)==lower(*p))||(k==2&&s[0]==p[0]&&s[1]==p[1])))){s+=k;p+=*p=='?'?1:j;continue;}
  if(!star)return 0;
  if(!*retry)return 0;
  retry+=character(retry);s=retry;p=star;
 }while(*p=='*')p++;return !*p;
}
int fm_match(const char*s,const char*p){const unsigned char*q=(const unsigned char*)p,*x=(const unsigned char*)s;int n;if(!*p)return 1;
 while(*q){if(*q=='*'||*q=='?')return wildcard(x,(const unsigned char*)p);q+=character(q);}
 while(*x){n=prefix((const char*)x,p);if(n)return 1;x+=character(x);}return 0;
}
static unsigned crc(unsigned value,const unsigned char*p,unsigned n){unsigned i;while(n--){value^=*p++;for(i=0;i<8;i++)value=(value>>1)^((0u-(value&1u))&0xedb88320u);}return value;}
static int same_info(const fm_info*a,const fm_info*b){return a->size==b->size&&a->attr==b->attr&&a->date==b->date&&a->time==b->time;}
void fm_job_init(fm_job*j,const fm_fs*fs){clear(j,sizeof(*j));j->fs=fs;j->nonce=1;}
static int cleanup(fm_job*j){
 const fm_fs*f=j->fs;unsigned i;int bad=0;
 if(j->input){if(f->close(f->context,j->input))bad=1;j->input=0;}
 if(j->output){if(f->close(f->context,j->output))bad=1;j->output=0;}
 if(j->temp_owned){if(f->remove(f->context,j->temporary))bad=1;else j->temp_owned=0;}
 if(j->backup_owned&&!j->committed){if(f->rename(f->context,j->backup,j->frames[j->depth].dest))bad=1;else j->backup_owned=0;}
 for(i=0;i<FM_DEPTH;i++)if(j->frames[i].find_open){if(f->find_close(f->context,&j->frames[i].find))bad=1;j->frames[i].find_open=0;}
 if(j->op!=FM_SEARCH&&f->sync(f->context))bad=1;
 return bad?FM_E_RECOVERY:0;
}
static unsigned fail(fm_job*j,int e){int c=cleanup(j);j->error=c?c:e;j->state=FM_FAILED;return j->state;}
static void finish_frame(fm_job*j,unsigned retained){
 j->has_frame=0;if(j->depth){j->depth--;j->frames[j->depth].retained|=retained;j->has_frame=1;}
 else {j->index++;j->roots_done++;}j->copy_phase=0;
}
int fm_job_start(fm_job*j,unsigned op,const char(*sources)[FM_PATH],unsigned count,const char*dest){
 const fm_fs*f=j->fs;unsigned nonce=j->nonce,i,k;
 if(j->state==FM_RUNNING||j->state==FM_CONFLICT)return FM_E_IO;
 if(!sources||!count||count>FM_BATCH||op<FM_COPY||op>FM_RENAME)return FM_E_PATH;
 for(i=0;i<count;i++)if(!fm_path_valid(sources[i])||(op!=FM_SEARCH&&length(sources[i])==3))return FM_E_PATH;
 if(op!=FM_SEARCH&&op!=FM_DELETE&&(!dest||!fm_path_valid(dest)))return FM_E_PATH;
 if(op==FM_RENAME&&count!=1)return FM_E_PATH;
 clear(j,sizeof(*j));j->fs=f;j->nonce=nonce;j->sources=sources;j->count=count;j->op=op;j->state=FM_RUNNING;
 if(dest&&!copy(j->destination,dest)){fail(j,FM_E_PATH);return FM_E_PATH;}
 /* Reject a batch containing parent+child; no repeated destructive work. */
 for(i=0;i<count;i++)for(k=i+1;k<count;k++)if(fm_equal(sources[i],sources[k])||fm_inside(sources[i],sources[k])||fm_inside(sources[k],sources[i])){fail(j,FM_E_PATH);return FM_E_PATH;}
 return 0;
}
int fm_job_search(fm_job*j,const char(*root)[FM_PATH],const char*pattern,int(*found)(void*,const char*,const fm_info*),void*ctx){int r;
 if(!pattern||length(pattern)>=FM_PATH||!found)return FM_E_PATH;
 r=fm_job_start(j,FM_SEARCH,root,1,0);if(r)return r;
 copy(j->pattern,pattern);j->found=found;j->found_context=ctx;return 0;
}
void fm_job_cancel(fm_job*j){if(j->state==FM_RUNNING||j->state==FM_CONFLICT)j->cancel=1;}
int fm_job_resolve(fm_job*j,unsigned choice){
 if(j->state!=FM_CONFLICT||choice<FM_REPLACE||choice>FM_ABORT)return FM_E_PATH;
 if(choice==FM_ABORT){j->cancel=1;j->state=FM_RUNNING;return 0;}
 if(choice==FM_REPLACE_ALL)j->policy=FM_REPLACE_ALL;
 if(choice==FM_SKIP_ALL)j->policy=FM_SKIP_ALL;
 if(choice==FM_SKIP||choice==FM_SKIP_ALL){j->skipped++;finish_frame(j,1);}else j->frames[j->depth].phase=2;
 j->state=FM_RUNNING;return 0;
}
static int unique(fm_job*j,char*out,const char*destination,char suffix){
 static const char hex[]="0123456789ABCDEF";char parent[FM_PATH],name[13];unsigned i,n,tries;fm_info st;int r;
 if(!copy(parent,destination))return 0;
 fm_parent(parent);
 for(tries=0;tries<128;tries++){n=++j->nonce;name[0]='~';name[1]='F';for(i=0;i<6;i++)name[2+i]=hex[(n>>(20-4*i))&15];name[8]='.';name[9]=suffix;name[10]='M';name[11]='P';name[12]=0;
  if(!fm_join(out,parent,name))return 0;
  r=j->fs->stat(j->fs->context,out,&st);if(r<0)return 0;if(!r)return 1;
 }return 0;
}
static unsigned transfer(fm_job*j){
 const fm_fs*f=j->fs;void*c=f->context;fm_frame*v=&j->frames[j->depth];fm_info st;unsigned n;int r;
 switch(j->copy_phase){
 case 1:
  if(!unique(j,j->temporary,v->dest,'T'))return fail(j,FM_E_IO);
  j->input=f->open(c,v->source,"rb");if(!j->input)return fail(j,FM_E_IO);
  j->output=f->open(c,j->temporary,"wb");if(!j->output)return fail(j,FM_E_IO);
  j->temp_owned=1;j->copied=j->checked=0;j->crc=j->check_crc=~0u;j->copy_phase=2;break;
 case 2:
  n=v->info.size-j->copied;if(n>FM_BUFFER)n=FM_BUFFER;
  if(n){r=f->read(c,j->input,j->buffer,n);if(r<=0||(unsigned)r>n)return fail(j,FM_E_IO);n=(unsigned)r;
   if(f->write(c,j->output,j->buffer,n)!=(int)n)return fail(j,FM_E_IO);
   j->crc=crc(j->crc,j->buffer,n);j->copied+=n;j->bytes+=n;break;}
  r=f->close(c,j->input);j->input=0;if(r)return fail(j,FM_E_IO);
  r=f->close(c,j->output);j->output=0;if(r||f->sync(c))return fail(j,FM_E_IO);
  if(f->stat(c,v->source,&st)!=1||!same_info(&v->info,&st))return fail(j,FM_E_CHANGED);
  j->input=f->open(c,j->temporary,"rb");if(!j->input)return fail(j,FM_E_IO);j->copy_phase=3;break;
 case 3:
  n=v->info.size-j->checked;if(n>FM_BUFFER)n=FM_BUFFER;
  if(n){r=f->read(c,j->input,j->buffer,n);if(r<=0||(unsigned)r>n)return fail(j,FM_E_IO);j->check_crc=crc(j->check_crc,j->buffer,(unsigned)r);j->checked+=(unsigned)r;break;}
  r=f->close(c,j->input);j->input=0;if(r||j->crc!=j->check_crc)return fail(j,FM_E_IO);
  if(f->stat(c,j->temporary,&st)!=1||st.size!=v->info.size)return fail(j,FM_E_CHANGED);
  j->copy_phase=4;break;
 case 4:
  /* Commit is one short step. A Cancel cannot interrupt between the two
   * renames; an unsuccessful second rename restores the old destination. */
  r=f->stat(c,v->dest,&st);if(r<0||r!=(int)j->dest_exists||(r&&!same_info(&st,&j->dest_before)))return fail(j,FM_E_CHANGED);
  j->committed=0;
  if(r){if(!unique(j,j->backup,v->dest,'B')||f->rename(c,v->dest,j->backup))return fail(j,FM_E_IO);j->backup_owned=1;}
  if(f->rename(c,j->temporary,v->dest))return fail(j,FM_E_IO);
  j->temp_owned=0;j->committed=1;
  if(f->sync(c))return fail(j,FM_E_RECOVERY);
  if(j->backup_owned){if(f->remove(c,j->backup))return fail(j,FM_E_RECOVERY);j->backup_owned=0;}
  if((j->op==FM_MOVE||j->op==FM_RENAME)&&f->remove(c,v->source))return fail(j,FM_E_IO);
  j->files++;finish_frame(j,0);break;
 default:return fail(j,FM_E_IO);
 }return j->state;
}
unsigned fm_job_step(fm_job*j){
 const fm_fs*f=j->fs;void*c=f->context;fm_frame*v,*child;fm_entry e;fm_info st;int r;unsigned i;
 if(j->state!=FM_RUNNING&&j->state!=FM_CONFLICT)return j->state;
 if(j->cancel){r=cleanup(j);j->error=r;j->state=r?FM_FAILED:FM_CANCELLED;return j->state;}
 if(j->state==FM_CONFLICT)return j->state;
 if(!j->has_frame){if(j->index==j->count){if(j->op!=FM_SEARCH&&f->sync(c))return fail(j,FM_E_IO);j->state=FM_DONE;return j->state;}
  v=&j->frames[0];clear(v,sizeof(*v));copy(v->source,j->sources[j->index]);
  if(j->op==FM_RENAME)copy(v->dest,j->destination);
  else if(j->op==FM_COPY||j->op==FM_MOVE){if(!fm_join(v->dest,j->destination,fm_leaf(v->source)))return fail(j,FM_E_PATH);}
  if((j->op==FM_COPY||j->op==FM_MOVE||j->op==FM_RENAME)&&(fm_equal(v->source,v->dest)||fm_inside(v->dest,v->source)))return fail(j,FM_E_SAME);
  j->has_frame=1;j->depth=0;
 }
 v=&j->frames[j->depth];
 if(j->copy_phase)return transfer(j);
 if(v->phase==0){
  if(f->stat(c,v->source,&v->info)!=1)return fail(j,FM_E_IO);
  if(j->op==FM_SEARCH&&j->depth&&fm_match(fm_leaf(v->source),j->pattern)){
   if(j->found(j->found_context,v->source,&v->info))return fail(j,FM_E_LIMIT);
  }
  if(j->op==FM_SEARCH){if(v->info.attr&FM_DIR)v->phase=3;else finish_frame(j,0);return j->state;}
  if(j->op==FM_DELETE){if(v->info.attr&FM_DIR)v->phase=3;else{if(f->remove(c,v->source))return fail(j,FM_E_IO);j->files++;finish_frame(j,0);}return j->state;}
  r=f->stat(c,v->dest,&st);if(r<0)return fail(j,FM_E_IO);
  if(r&&!!(st.attr&FM_DIR)!=!!(v->info.attr&FM_DIR))return fail(j,FM_E_TYPE);
  if(v->info.attr&FM_DIR){
   if(j->op==FM_RENAME){if(r)return fail(j,FM_E_TYPE);if(f->rename(c,v->source,v->dest))return fail(j,FM_E_IO);j->dirs++;finish_frame(j,0);return j->state;}
   if(!r&&f->mkdir(c,v->dest))return fail(j,FM_E_IO);
   v->phase=3;return j->state;}
  j->dest_exists=(unsigned)r;if(r)j->dest_before=st;else clear(&j->dest_before,sizeof(st));
  if(r&&j->policy!=FM_REPLACE_ALL){
   if(j->policy==FM_SKIP_ALL){j->skipped++;finish_frame(j,1);return j->state;}
   v->phase=1;j->state=FM_CONFLICT;return j->state;
  }v->phase=2;
 }
 if(v->phase==2){
  if((j->op==FM_MOVE||j->op==FM_RENAME)&&lower((unsigned char)v->source[0])==lower((unsigned char)v->dest[0])&&!j->dest_exists){
   if(f->rename(c,v->source,v->dest))return fail(j,FM_E_IO);
   j->files++;finish_frame(j,0);return j->state;
  }
  j->copy_phase=1;return j->state;
 }
 if(v->phase==3||v->phase==4){
  r=v->find_open?f->next(c,&v->find,&e):f->first(c,v->source,&v->find,&e);
  if(r<0)return fail(j,FM_E_IO);
  if(r){v->find_open=1;v->phase=4;
   if((e.name[0]=='.'&&!e.name[1])||(e.name[0]=='.'&&e.name[1]=='.'&&!e.name[2]))return j->state;
   if(j->depth+1>=FM_DEPTH)return fail(j,FM_E_DEPTH);
   child=&j->frames[j->depth+1];clear(child,sizeof(*child));
   if(!fm_join(child->source,v->source,e.name))return fail(j,FM_E_PATH);
   if(j->op==FM_COPY||j->op==FM_MOVE||j->op==FM_RENAME)if(!fm_join(child->dest,v->dest,e.name))return fail(j,FM_E_PATH);
   j->depth++;return j->state;
  }
  if(v->find_open){if(f->find_close(c,&v->find))return fail(j,FM_E_IO);v->find_open=0;}
  if((j->op==FM_DELETE||j->op==FM_MOVE||j->op==FM_RENAME)&&!v->retained){if(f->rmdir(c,v->source))return fail(j,FM_E_IO);}
  i=v->retained;j->dirs++;finish_frame(j,i);return j->state;
 }
 return j->state;
}
