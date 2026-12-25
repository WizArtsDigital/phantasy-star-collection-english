#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
unsigned char *rom; long romlen;
static int kos(long pos,unsigned char*out,int maxout,long*used,int*term){
  int n=0; unsigned desc; int nb; *term=0;
  #define GETD() do{ if(pos+1>=romlen) return -1; desc=rom[pos]|(rom[pos+1]<<8); pos+=2; nb=16;}while(0)
  #define BIT(b) do{ b=desc&1; desc>>=1; nb--; if(nb==0) GETD(); }while(0)
  GETD();
  while(n<maxout){
    int b; BIT(b);
    if(b){ if(pos>=romlen) return -1; out[n++]=rom[pos++]; continue;}
    BIT(b); int off,cnt;
    if(b){ if(pos+1>=romlen) return -1; int lo=rom[pos],hi=rom[pos+1]; pos+=2; off=(((hi&0xF8)<<5)|lo)-0x2000; cnt=hi&7;
      if(cnt==0){ if(pos>=romlen) return -1; int c=rom[pos++]; if(c==0){*used=pos; *term=1; return n;} if(c==1) continue; cnt=c+1;} else cnt+=2;
    } else { int b1,b2; BIT(b1); BIT(b2); cnt=(b1<<1|b2)+2; if(pos>=romlen) return -1; off=rom[pos++]-0x100; }
    if(-off>n) return -1;
    for(int k=0;k<cnt && n<maxout;k++){ out[n]=out[n+off]; n++; }
  }
  *used=pos; return n;
}
int main(int argc,char**argv){
  FILE*f=fopen(argv[1],"rb"); fseek(f,0,2); romlen=ftell(f); rewind(f); rom=malloc(romlen); if(!fread(rom,1,romlen,f)) return 1; fclose(f);
  static unsigned char out[70000]; long last=-1;
  for(long i=0;i<romlen-4;i+=2){
    long used; int term; int n=kos(i,out,65536,&used,&term); if(n<64||!term) continue;
    if(i<last) continue; // skip offsets inside previous stream
    int cnt[256]={0}; for(int k=0;k<n;k++) cnt[out[k]]++;
    int uniq=0,top=0; double H=0; for(int k=0;k<256;k++){ if(cnt[k]){uniq++; double p=(double)cnt[k]/n; H-=p*log2(p); if(cnt[k]>top) top=cnt[k];}}
    printf("%06lx used %ld dec %d uniq %d H %.2f top %.2f\n",i,used-i,n,uniq,H,(double)top/n);
    last=used;
  }
}
