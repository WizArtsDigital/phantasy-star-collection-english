// Headless Ymir test rig: reads commands on stdin, answers "ok" lines on stdout.
#include <ymir/ymir.hpp>
#include <ymir/media/loader/loader.hpp>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
#include <vector>
using namespace ymir;
static std::unique_ptr<Saturn> S; static uint16 pad=0; static std::vector<uint32> fb; static uint32 fw,fh; static bool want=false;
static void Report(peripheral::PeripheralReport&r,void*){ r.report.controlPad.buttons=static_cast<peripheral::Button>(uint16(~pad)&0xFFF8); }
static FILE*rv=nullptr,*ra=nullptr;
static void Frame(uint32*p,uint32 w,uint32 h,void*){ fw=w;fh=h; if(rv){uint32 hd[2]={w,h};fwrite(hd,4,2,rv);fwrite(p,4,w*h,rv);} if(want)fb.assign(p,p+w*h); }
static uint8* at(uint32 a){ a&=0x07FFFFFF; if(a>=0x200000&&a<0x300000)return &S->mem.WRAMLow[a-0x200000]; if(a>=0x06000000)return &S->mem.WRAMHigh[a&0xFFFFF]; return nullptr; }
struct H{ void R(peripheral::PeripheralReport&r){Report(r,nullptr);} void A(sint16 l,sint16 r){ if(ra){sint16 x[2]={l,r};fwrite(x,2,2,ra);} } void F(uint32*p,uint32 w,uint32 h){Frame(p,w,h,nullptr);} } hh;
int main(int c,char**v){
  S=std::make_unique<Saturn>();
  { std::ifstream f(v[1],std::ios::binary); std::vector<uint8> b((std::istreambuf_iterator<char>(f)),{}); S->LoadIPL(std::span<uint8,sys::kIPLSize>(b.data(),sys::kIPLSize)); }
  std::error_code e; S->LoadInternalBackupMemoryImage(v[3],false,e); if(e)std::cerr<<e.message()<<"\n";
  media::Disc d; if(!media::LoadDisc(v[2],d,true,[](media::MessageType,std::string m){std::cerr<<m<<"\n";})){std::cerr<<"disc failed\n";return 1;}
  if(c>4){ bup::BackupMemory m; m.CreateInMemory(bup::BackupMemorySize::_4Mbit); if(std::string(v[4])=="fmt")m.Format(); S->InsertCartridge<cart::BackupMemoryCartridge>(std::move(m)); }
  S->LoadDisc(std::move(d)); S->AutodetectRegion();
  auto&p=S->SMPC.GetPeripheralPort1(); p.SetPeripheralReportCallback(util::MakeClassMemberOptionalCallback<&H::R>(&hh)); p.ConnectControlPad();
  S->VDP.SetSoftwareRenderCallback(util::MakeClassMemberOptionalCallback<&H::F>(&hh)); S->SCSP.SetSampleCallback(util::MakeClassMemberOptionalCallback<&H::A>(&hh)); S->Reset(true);
  std::map<std::string,std::unique_ptr<savestate::SaveState>> st; std::string l;
  puts("ready");fflush(stdout);
  while(std::getline(std::cin,l)){ std::istringstream i(l); std::string k; i>>k;
    if(k=="run"){ unsigned b;int n; i>>std::hex>>b>>std::dec>>n; pad=b; for(int f=0;f<n;f++)S->RunFrame(); pad=0; }
    else if(k=="shot"){ std::string f;i>>f; want=true; S->RunFrame(); S->RunFrame(); want=false; std::ofstream o(f,std::ios::binary); uint32 h[2]={fw,fh}; o.write((char*)h,8); o.write((char*)fb.data(),fb.size()*4); }
    else if(k=="vram"){ std::string f;i>>f; auto s=std::make_unique<savestate::SaveState>(); S->SaveState(*s); std::ofstream o(f,std::ios::binary); o.write((char*)s->vdp.VRAM2.data(),s->vdp.VRAM2.size()); }
    else if(k=="save"){ std::string n;i>>n; auto s=std::make_unique<savestate::SaveState>(); S->SaveState(*s); st[n]=std::move(s); }
    else if(k=="load"){ std::string n;i>>n; if(!st.count(n)||!S->LoadState(*st[n])){puts("err");fflush(stdout);continue;} }
    else if(k=="rd"){ uint32 a,n;i>>std::hex>>a>>n; std::string o; char t[3]; for(uint32 x=0;x<n;x++){auto*q=at(a+x);snprintf(t,3,"%02x",q?*q:0);o+=t;} puts(o.c_str());fflush(stdout);continue; }
    else if(k=="wr"){ uint32 a;std::string h;i>>std::hex>>a>>h; for(size_t x=0;x+1<h.size();x+=2)if(auto*q=at(a+x/2))*q=std::stoi(h.substr(x,2),0,16); }
    else if(k=="dump"){ std::string r,f;i>>r>>f; std::ofstream o(f,std::ios::binary); if(r=="lo")S->mem.DumpWRAMLow(o); else if(r=="hi")S->mem.DumpWRAMHigh(o); }
    else if(k=="rec"){ std::string f;i>>f; if(rv)fclose(rv); if(ra)fclose(ra); rv=ra=nullptr; if(f!="off"){ rv=fopen((f+".vid").c_str(),"wb"); ra=fopen((f+".pcm").c_str(),"wb"); } }
    else if(k=="reset")S->Reset(true);
    else if(k=="pc"){ printf("%08x %08x\n",S->masterSH2.GetProbe().PC(),S->masterSH2.GetProbe().PR());fflush(stdout);continue; }
    else if(k=="quit")break;
    puts("ok");fflush(stdout);
  } }
