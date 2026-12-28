// Synthetic protocol examples constructed from measured envelope facts.
#include "wire_decoder.h"
#include <cassert>
#include <fstream>
#include <vector>
#include <set>
using namespace gaszu_wire;
std::vector<uint8_t> frame(uint8_t address,bool setup=false){
  std::vector<uint8_t> p(319,0);p[0]=address;p[1]=0x10;p[2]=0x16;p[3]=setup?0x1e:0x20;p[5]=1;p[6]=2;
  auto crc=modbus_crc(p.data(),9);p[9]=crc&255;p[10]=crc>>8;
  auto *r=p.data()+11;r[0]=0x55;r[1]=0xaa;r[2]=0xeb;r[3]=0x90;r[4]=setup?1:2;
  for(unsigned j=0;j<16;++j){r[6+2*j]=0xe4;r[7+2*j]=0x0c;} // 3.300 V generated, not captured
  r[70]=255;r[71]=255;r[74]=0xe4;r[75]=0x0c;r[150]=0x40;r[151]=0xce; // 52.800 V
  r[158]=0x30;r[159]=0xf8;r[160]=255;r[161]=255; // -2 A
  r[173]=55;r[190]=99;r[234]=0xa0;r[235]=0x14; // 52.80 V
  r[214]=0x3f;r[144]=250;r[162]=240;r[164]=230;r[254]=200;r[256]=210;r[258]=220;
  r[198]=1;r[199]=1;for(unsigned i=0;i<16;++i)r[80+2*i]=50;
  r[178]=0x40;r[179]=0x0d;r[180]=3; // 200 Ah
  if(setup){r[114]=16;r[126]=1;r[270]=address;}
  unsigned sum=0;for(unsigned i=0;i<299;++i)sum+=r[i];r[299]=uint8_t(sum);
  for(unsigned i=0;i<6;++i)p[311+i]=p[i];
  crc=modbus_crc(p.data()+311,6);p[317]=crc&255;p[318]=crc>>8;return p;
}
int main(int argc,char**argv){
  Decoder d; std::vector<Observation> out;
  auto cb=[&](const Observation &v){out.push_back(v);};
  auto feed=[&](const std::vector<uint8_t>&v){for(auto x:v)d.feed(x,cb);};
  if(argc==2||argc==3){const bool candidate=argc==3;d.set_stage_candidate(candidate);std::ifstream in(argv[1],std::ios::binary);assert(in);char c;unsigned setups=0;std::array<int,16> setup_counts{};
    auto setupcb=[&](const SettingsObservation &v){assert(v.valid);++setups;++setup_counts[v.address];for(bool present:v.values.present)assert(present);};
    while(in.get(c))d.feed(uint8_t(c),0,60000,cb,setupcb);
    assert(d.accepted==16);assert(d.settings==8&&setups==8);for(int i=1;i<=4;++i)assert(setup_counts[i]==2);assert(out.size()==16);std::array<int,16> counts{};unsigned valid_balance=0;for(auto v:out){++counts[v.address];for(bool present:v.extras.present)assert(present);for(unsigned j=0;j<telemetry_count;++j){if(j==38){if(v.present[j])++valid_balance;}else if(j==41||j==42){assert(v.present[j]==candidate);if(candidate)assert(v.raw[j]==0);}else assert(v.present[j]);}}for(int i=1;i<=4;++i)assert(counts[i]==4);assert(valid_balance==12);return 0;}
  for(auto b:std::array<uint8_t,5>{1,2,3,4,15})feed(frame(b));
  assert(out.size()==5&&out[4].address==15&&out[0].voltage_mv==52800&&out[0].current_ma==-2000&&out[0].soc==55);
  assert(out[0].value(18)=="3.300");assert(out[0].value(0)=="52.80");assert(out[0].value(43)=="0.050");assert(out[0].value(32)=="22.0");assert(out[0].value(41).empty()&&out[0].value(42).empty());
  feed(frame(2,true));assert(d.settings==1&&out.size()==5);feed(frame(2));assert(out.back().value(38)=="1");out.pop_back();
  auto bad=frame(3);bad[30]^=1;feed(bad);assert(out.size()==5);feed(frame(3));assert(out.size()==6);
  bad=frame(3);bad[311]=4;auto crc=modbus_crc(bad.data()+311,6);bad[317]=crc&255;bad[318]=crc>>8;feed(bad);assert(out.size()==6);
  bad=frame(3);bad[9]^=1;feed(bad);assert(out.size()==6);
  bad=frame(3);bad.erase(bad.begin()+50);feed(bad);assert(out.size()==6);feed(frame(4));assert(out.size()==7);
  auto no_request=frame(1);no_request.erase(no_request.begin(),no_request.begin()+11);feed(no_request);assert(out.size()==7);
  feed(frame(0));assert(out.size()==7);feed(frame(16));assert(out.size()==7);feed(frame(1));assert(out.size()==8);
  d.reset();bad=frame(3);bad.resize(200);feed(bad);d.reset();feed(frame(2));assert(out.size()==9);
  std::set<std::string> fields;for(unsigned i=0;i<field_count;++i){auto f=meta(i);assert(!f.key.empty());assert(fields.insert(f.key).second);}assert(fields.size()==66);
  // Synthetic edge cases, not captured values: probe presence, signed values,
  // unknown balance state, invalid SOC/SOH and wire resistance sentinel.
  auto edit_record=[&](auto modify){auto v=frame(1);modify(v.data()+11);unsigned check=0;for(unsigned i=0;i<299;++i)check+=v[11+i];v[310]=uint8_t(check);return v;};
  auto malformed=edit_record([](uint8_t*r){r[173]=101;});unsigned n=out.size();feed(malformed);assert(out.size()==n+1&&!out.back().present[2]);++n;
  malformed=edit_record([](uint8_t*r){r[70]=0xfe;});feed(malformed);assert(out.size()==n);
  auto edge=edit_record([](uint8_t*r){r[190]=101;r[214]=0x31;r[254]=0xff;r[255]=0;r[256]=0x2c;r[257]=1;r[258]=0xec;r[259]=0xff;r[172]=2;r[198]=5;r[80]=255;r[81]=255;});
  feed(edge);const auto &e=out.back();assert(!e.present[23]&&!e.present[30]&&!e.present[31]&&!e.present[36]&&!e.present[43]);assert(e.value(32)=="-2.0"&&e.value(33)=="30.0"&&e.value(35)=="1");assert(e.value(61)=="1"&&e.value(62)=="1");
  feed(edit_record([](uint8_t*r){r[172]=100;}));assert(!out.back().present[35]);
  feed(edit_record([](uint8_t*r){r[6]=0;r[7]=0;}));assert(!out.back().present[3]&&!out.back().present[43]&&!out.back().present[19]&&out.back().present[0]&&out.back().present[4]);
  // Verify new SETUP fields at exact primary offsets and embedded address.
  unsigned settings_seen=0;bool valid=false;SettingsObservation last;
  auto setupcb=[&](const SettingsObservation &v){++settings_seen;valid=v.valid;last=v;};
  auto feed_setup=[&](const std::vector<uint8_t>&v,uint32_t now){for(auto x:v)d.feed(x,now,60000,cb,setupcb);};
  auto setting=frame(2,true);setting[17]=0xe4;setting[18]=0x0c;setting[19]=0;setting[20]=0;unsigned check=0;for(unsigned i=0;i<299;++i)check+=setting[11+i];setting[310]=uint8_t(check);feed_setup(setting,100);assert(valid&&settings_seen==1&&last.address==2);
  assert(last.values.present[0]&&last.values.value(0,setup_fields[0])=="3.300");
  setting[281]=3;check=0;for(unsigned i=0;i<299;++i)check+=setting[11+i];setting[310]=uint8_t(check);feed_setup(setting,200);assert(!valid&&settings_seen==2); // embedded address mismatch
  // Invalid flags are absent; other settings remain valid, no fake values.
  setting=frame(2,true);setting[11+126]=3;check=0;for(unsigned i=0;i<299;++i)check+=setting[11+i];setting[310]=uint8_t(check);feed_setup(setting,400);assert(valid&&settings_seen==3);assert(!last.values.present[30]);
  d.expire_setup(31000,30000);feed(frame(2));assert(out.back().value(38).empty());
  d.set_stage_candidate(true);feed(frame(1));assert(out.back().value(41)=="0"&&out.back().value(42)=="0");
  feed(edit_record([](uint8_t*r){r[278]=0x20;r[279]=0x03;r[280]=1;}));assert(out.back().value(41)=="800"&&out.back().value(42)=="1");
  feed(edit_record([](uint8_t*r){r[278]=0x01;r[280]=2;}));assert(out.back().value(41)=="1"&&out.back().value(42)=="2");
  feed(edit_record([](uint8_t*r){r[280]=3;}));assert(!out.back().present[41]&&!out.back().present[42]);
  feed(edit_record([](uint8_t*r){r[278]=255;r[279]=255;r[280]=2;}));assert(!out.back().present[41]&&out.back().present[42]);
  feed(edit_record([](uint8_t*r){r[278]=1;r[280]=0;}));assert(!out.back().present[41]&&out.back().present[42]);
  return 0;
}
