#pragma once
// Independently derived experimental profile: manufacturer register types,
// verified real capture envelope and independent BLE comparison. Licensing
// review required before a complete MIT release; do not treat as production.
#include "field_contract.h"
#include "extra_fields.h"
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
namespace gaszu_wire {
struct Observation {
  uint8_t address=0,soc=0;
  uint32_t voltage_mv=0, balance_setup_at=0;
  int32_t current_ma=0;
  std::array<uint16_t,16> cells{};
  ExtraValues<data_field_count> extras;
  std::array<int64_t,telemetry_count> raw{};
  std::array<bool,telemetry_count> present{};
  void put(unsigned i,int64_t n){if(i<telemetry_count){raw[i]=n;present[i]=true;}}
  std::string value(unsigned i) const {
    if(i>=telemetry_count||!present[i])return {};
    unsigned decimals=meta(i).decimals;
    if(!decimals)return std::to_string(raw[i]);
    // Integer formatting avoids losing precision in large cycle-capacity values.
    uint64_t magnitude=raw[i]<0?uint64_t(-raw[i]):uint64_t(raw[i]);
    uint64_t divisor=1;for(unsigned n=0;n<decimals;++n)divisor*=10;
    std::string fraction=std::to_string(magnitude%divisor);
    return std::string(raw[i]<0?"-":"")+std::to_string(magnitude/divisor)+"."+std::string(decimals-fraction.size(),'0')+fraction;
  }
};
inline uint16_t modbus_crc(const uint8_t *p,size_t n){
  uint16_t v=0xffff; for(size_t i=0;i<n;++i){v^=p[i]; for(unsigned j=0;j<8;++j)v=(v&1u)?uint16_t((v>>1)^0xa001u):uint16_t(v>>1);} return v;
}
inline uint16_t little16(const uint8_t *p){return uint16_t(p[0])|(uint16_t(p[1])<<8);}
inline uint32_t little32(const uint8_t *p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
// Signed conversion explicitly follows the manufacturer's INT32 definition;
// avoid implementation-defined narrowing from an arbitrary unsigned value.
inline int32_t signed32(const uint8_t *p){const uint32_t n=little32(p);return int32_t(n<=0x7fffffffu?int64_t(n):int64_t(n)-0x100000000ll);}
inline int16_t signed16(const uint8_t *p){const uint16_t n=little16(p);return int16_t(n<=0x7fff?int32_t(n):int32_t(n)-65536);}
class Decoder {
 public:
  static constexpr size_t length=319;  // 11-byte request + 300-byte data + 8-byte echo
  void set_stage_candidate(bool enabled){stage_candidate_=enabled;}
  void reset(){used_=0; setup_.fill({});}
  void reset_framing(){used_=0;}
  void expire_setup(uint32_t now,uint32_t ttl){for(auto &entry:setup_)if(entry.valid&&uint32_t(now-entry.at)>=ttl)entry.valid=false;}
  uint32_t accepted=0, settings=0, rejected=0;
  template<class F> void feed(uint8_t byte,F emit){feed(byte,0,30000,emit);}
  template<class F> void feed(uint8_t byte,uint32_t now,uint32_t ttl,F emit){feed(byte,now,ttl,emit,[](const SettingsObservation&){});}
  template<class F,class S> void feed(uint8_t byte,uint32_t now,uint32_t ttl,F emit,S emit_setup){
    data_[used_++]=byte;
    if(used_<length)return;
    const uint8_t *p=data_.data(),*record=p+11,*ack=record+300;
    // Real captures show function 0x10, one register, zero data value, with
    // two checked CRCs and the first six request bytes echoed in the ACK.
    // Restrict to the observed 0x1620 DATA and 0x161e SETUP subprofiles.
    bool request = p[0]>=1&&p[0]<=15&&p[1]==0x10&&p[2]==0x16&&
        (p[3]==0x20||p[3]==0x1e)&&p[4]==0&&p[5]==1&&p[6]==2&&p[7]==0&&p[8]==0;
    bool record_marker=record[0]==0x55&&record[1]==0xaa&&record[2]==0xeb&&record[3]==0x90&&record[5]==0&&record[4]==(p[3]==0x20?2:1);
    bool checked=request&&record_marker&&modbus_crc(p,11)==0&&modbus_crc(ack,8)==0;
    if(checked){
      unsigned sum=0;for(size_t i=0;i<299;++i)sum+=record[i];
      checked=uint8_t(sum)==record[299];
      for(size_t i=0;i<6;++i)checked=checked&&(p[i]==ack[i]);
    }
    if(checked){
      if(p[3]==0x1e){
        ++settings;
        // Manufacturer SETUP page 0x1000 has the same observed six-byte
        // envelope. CellCount and BalanEN at page offsets 108 and 120.
        uint32_t count=little32(record+114),enabled=little32(record+126);
        const uint32_t reported_address=little32(record+270);
        // Bound SETUP to the independently echoed address and captured cell
        // profile. A conflicting embedded address invalidates settings only.
        const bool valid=count==16&&reported_address==p[0];
        setup_[p[0]]={valid&&enabled<=1,uint8_t(enabled),now};
        SettingsObservation settings_value;settings_value.address=p[0];settings_value.at=now;settings_value.valid=valid;
        if(valid)decode_extra(record,setup_fields,settings_value.values);else ++rejected;
        emit_setup(settings_value);
      }
      else{
        Observation out;
        if(decode(record,p[0],out)){
          expire_setup(now,ttl);const auto &setting=setup_[p[0]];
          if(setting.valid){out.put(38,setting.enabled);out.balance_setup_at=setting.at;}
          ++accepted;emit(out);
        }else ++rejected;
      }
      used_=0; return;
    }
    if(request&&record_marker)++rejected;
    // A bad or partial record is never associated with a later request. Search
    // for the next exact contiguous request and validated response. Bounded
    // memory even for noise, gaps, or an unsupported protocol variant.
    for(size_t i=1;i<length;++i)data_[i-1]=data_[i];
    --used_;
  }
 private:
  bool decode(const uint8_t *record,uint8_t address,Observation &v) const {
    // V1.1 public register map 0x1200 + observed six-byte record prefix.
    // Only the captured 16-cell profile is enabled; other masks require evidence.
    if(little32(record+70)!=0xffffu)return false;
    v.address=address;v.soc=record[173];v.voltage_mv=little32(record+150);v.current_ma=signed32(record+158);
    for(size_t i=0;i<v.cells.size();++i)v.cells[i]=little16(record+6+2*i);
    // Verified DATA register-page alignment: V1.1 offset + six-byte envelope.
    // Old voltage identity uses the separately documented centivolt register.
    const uint16_t cv=little16(record+234);if(cv&&cv!=0xffffu)v.put(0,cv);
    if(v.current_ma!=INT32_MIN)v.put(1,v.current_ma);
    if(v.soc<=100)v.put(2,v.soc);
    uint16_t lo=65535,hi=0;uint32_t sum=0;unsigned low_index=0,high_index=0;bool complete=true;
    for(unsigned i=0;i<16;++i){
      const uint16_t cell=v.cells[i];if(cell==0||cell==0xffffu){complete=false;continue;}v.put(3+i,cell);sum+=cell;
      if(cell<lo){lo=cell;low_index=i+1;}if(cell>hi){hi=cell;high_index=i+1;}
      // Reported balancing-wire resistance, not configured compensation.
      const uint16_t resistance=little16(record+80+2*i);
      if(resistance<0x8000u)v.put(43+i,resistance);
    }
    v.put(59,16);
    if(complete){v.put(19,lo);v.put(20,hi);v.put(21,hi-lo);v.put(60,(sum+8)/16);v.put(61,low_index);v.put(62,high_index);}
    const uint32_t power=little32(record+154);if(power!=UINT32_MAX)v.put(22,power);
    if(record[190]<=100)v.put(23,record[190]);
    const int32_t capacity=signed32(record+174);if(capacity>=0)v.put(24,capacity);
    const uint32_t full=little32(record+178);if(full>0&&full!=0xffffffffu)v.put(25,full);
    for(unsigned j=0;j<3;++j){const unsigned offsets[]={182,186,194};const uint32_t raw=little32(record+offsets[j]);if(raw!=UINT32_MAX)v.put(26+j,raw);}
    const uint8_t probes=record[214];
    // V1.1 labels @254 TempBat3 and @258 TempBat5. The existing BLE/MQTT
    // probe-3 presentation on observed hardware corresponds to @258, not @254;
    // keep the historical physical identity and use the matching mask bit 5.
    // Exact simultaneous sensor change is still a migration acceptance test.
    const unsigned offsets[]={144,162,164,258,256};
    const unsigned mask_bits[]={0,1,2,5,4};
    for(unsigned j=0;j<5;++j){if(probes&(1u<<mask_bits[j])){int16_t t=signed16(record+offsets[j]);if(t!=INT16_MIN&&t!=INT16_MAX)v.put(29+j,t);}}
    const int16_t balance_current=signed16(record+170);if(balance_current!=INT16_MIN)v.put(34,balance_current);
    // V1.1 specifies 0=off, 1/2=two balancing directions. Only zero
    // observed so far; undocumented legacy value 100 is not guessed.
    if(record[172]<=2)v.put(35,record[172]!=0);
    if(record[198]<=1)v.put(36,record[198]);
    if(record[199]<=1)v.put(37,record[199]);
    if(record[215]<=1)v.put(39,record[215]);
    const int16_t heat_current=signed16(record+236);if(heat_current!=INT16_MIN)v.put(40,heat_current);
    // Beyond V1.1 page: independent JK02 BLE + FW19.30 Modbus evidence
    // corroborates candidate offsets. Explicit bench profile only; FW15
    // observed baseline 0/0, stage changes still require verification.
    if(stage_candidate_&&record[280]<=2){
      const uint16_t seconds=little16(record+278);v.put(42,record[280]);
      if(seconds<=65530u&&(record[280]!=0||seconds==0))v.put(41,seconds);
    }
    decode_extra(record,data_fields,v.extras);
    // Raw report has five temperature channels plus MOS. Respect the
    // documented presence bit for canonical TempBat3 (not historical BLE 3).
    for(size_t i=0;i<data_field_count;++i){const char *key=data_fields[i].key;
      if((!std::strcmp(key,"manufacturer_tempbat3")&&!(probes&8u))||(!std::strcmp(key,"balance_state")&&v.extras.raw[i]>2)||
         ((!std::strcmp(key,"pack_voltage_precise")||!std::strcmp(key,"reported_cell_average"))&&v.extras.raw[i]==0))v.extras.present[i]=false;
    }
    return true;
  }
  template<size_t N> static void decode_extra(const uint8_t *record,const ExtraField (&fields)[N],ExtraValues<N> &out){
    // All bounds are also checked statically against the 299-byte body.
    for(size_t i=0;i<N;++i){const auto &f=fields[i];if(f.offset+f.width>299||f.width==0||f.width>4)continue;
      const uint8_t *p=record+f.offset;
      uint32_t word=0;for(unsigned j=0;j<f.width;++j)word|=uint32_t(p[j])<<(8*j);
      if(!f.mask&&!f.sign&&word==(f.width==4?UINT32_MAX:((1u<<(8*f.width))-1)))continue;
      int64_t n=f.sign?(f.width==4?signed32(p):f.width==2?signed16(p):int64_t(int8_t(*p))):int64_t(word);
      if(f.sign&&(n==INT32_MIN||(f.width==2&&n==INT16_MIN)||(f.width==2&&n==INT16_MAX)))continue;
      if(f.bit>=0)n=(word>>f.bit)&1u;
      if(f.boolean_enum&&(n!=0&&n!=1))continue;
      out.raw[i]=n;out.present[i]=true;
    }
  }
  struct Setup {bool valid=false;uint8_t enabled=0;uint32_t at=0;};
  bool stage_candidate_=false;
  std::array<Setup,16> setup_{};
  std::array<uint8_t,length> data_{};size_t used_=0;
};
}
