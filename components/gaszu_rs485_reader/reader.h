// SPDX-License-Identifier: MIT
#pragma once
#include "esphome/core/component.h"
#include "esphome/core/hal.h"
#include "esphome/components/uart/uart.h"
#include "esphome/components/mqtt/mqtt_client.h"
#include "esphome/components/time/real_time_clock.h"
#include "freshness.h"
#include "wire_decoder.h"
#include <array>
#include <cstdio>
#include <string>
namespace esphome::gaszu_rs485_reader {
/*
 * FUTURE CONTROL EXTENSION — DESIGN ONLY, COMPILED OUT BY OMISSION.
 * This RX-only component deliberately does not inherit or instantiate a
 * command transport, register map or MQTT command subscriber. A future
 * separate component must implement verified independent RS485-1 or another
 * separately authorized transport; never turn this RS485-2 sniffer into a
 * second master while YamBMS owns the bus. The validator rejects TX and
 * automatic direction control in this component even if comments are removed.
 *
 * Proposed integration boundary (pseudocode, not callable C++):
 *   CommandRequest { pack_identity; field; requested_value; request_id; }
 *   validate model + hardware + firmware + independent transport ownership
 *   resolve only manufacturer-documented, approved writable field descriptor
 *   validate supported units/range and current configuration/read freshness
 *   show exact old/new value and obtain explicit confirmation and authorization
 *   execute through dedicated authenticated controller, one operation at a time
 *   read back the field; report confirmed, rejected, timeout, or uncertain
 *   on timeout no automatic repeat; reconcile fresh readback before retry
 *
 * Implementation belongs in a DIFFERENT component; removing this block or
 * a YAML comment cannot enable it. No arbitrary raw writes, resets, safety
 * protection bypass, or MQTT payload-to-register passthrough are permitted.
 * See CONTROL-FUTURE.md for opt-in/transport and test requirements.
 */
class Reader : public Component, public uart::UARTDevice {
 public:
  void set_bridge_id(std::string id){bridge_id_=std::move(id);}
  void set_discovery_prefix(std::string prefix){discovery_=std::move(prefix);}
  void set_freshness_ms(uint32_t ms){freshness_ms_=ms; freshness_=gaszu_wire::Freshness(ms);}
  void set_time(time::RealTimeClock *clock){clock_=clock;}
  void set_stage_candidate(bool enabled){stage_candidate_=enabled;decoder_.set_stage_candidate(enabled);}
  void loop() override {
    const uint32_t now=millis(); uptime_ms_+=uint32_t(now-last_loop_);last_loop_=now;
    auto *client=mqtt::global_mqtt_client;
    if (!client || !client->is_connected()) {
      if(freshness_.ready()||reset_step_){freshness_.disconnect();reset_step_=0;packs_.fill({});decoder_.reset();}
    } else if(!freshness_.ready()) {
      // Reset all retained address availability and presence before bridge online.
      // One QoS1 operation per loop; failed submissions retry the same step.
      if(reset_step_<48){const uint8_t address=uint8_t(reset_step_/3);
        const std::string topic=reset_step_%3==0?base(address)+"/availability":base(address)+(reset_step_%3==1?"/diagnostics/seen":"/diagnostics/time_valid");
        if(send(topic,"offline",true))++reset_step_;
      } else if(send(bridge()+"/availability","online",true)) {freshness_.connected();decoder_.reset();}
    }
    if(uint32_t(now-last_byte_ms_)>=250u)decoder_.reset_framing();
    decoder_.expire_setup(now,freshness_ms_);
    for (unsigned n=0;n<512 && available();++n) {
      uint8_t byte=0;if(!read_byte(&byte))break;last_byte_ms_=now;
      decoder_.feed(byte,now,freshness_ms_,[&](const gaszu_wire::Observation &value){
        if(freshness_.ready()) observe(value,now);
      });
    }
    if(!freshness_.ready())return;
    // Publish at most a small bounded batch per loop. Pack queues hold only
    // their newest observation, never replay older measurements after delay.
    unsigned work=0;
    for(unsigned n=0;n<15&&work<4;++n){round_robin_=(round_robin_%15)+1;if(packs_[round_robin_].seen){service(uint8_t(round_robin_),now);++work;}}
  }
 private:
  struct Pack {
    gaszu_wire::Observation latest{};
    uint64_t seen_ms=0,diag_ms=0;
    uint32_t generation=0, cycle_generation=0;
    std::string last_at;
    unsigned discover=0,next_field=0,diag_step=0;
    bool seen=false,marked_seen=false,online=false,pending=false,unsupported_sent=false,diag_pending=false;
  };
  std::string bridge() const{return "jkbms_bridge/"+bridge_id_;}
  std::string base(uint8_t a) const{return bridge()+"/BMS_"+std::to_string(a);}
  std::string device(uint8_t a) const{return "jkbms_"+bridge_id_+"_bms_"+std::to_string(a);}
  static std::string lowercase(std::string s){for(char &c:s)if(c>='A'&&c<='Z')c=char(c+('a'-'A'));return s;}
  bool send(const std::string &topic,const std::string &value,bool retain) {
    auto *c=mqtt::global_mqtt_client;
    return c && c->is_connected() && c->publish(topic,value,retain?1:0,retain);
  }
  bool discover(uint8_t address,unsigned index){
    const auto f=gaszu_wire::meta(index);const auto b=base(address),d=device(address);
    const auto id=d+(f.diagnostic?"_diag_":"_")+lowercase(f.key);
    const std::string domain=f.binary?"binary_sensor":"sensor";
    const std::string state=b+(f.diagnostic?"/diagnostics/":"/")+f.key;
    const std::string label=index==63?"Stan komunikacji BMS":index==64?"Ostatnia poprawna DATA":index==65?"Wiek DATA":f.key;
    std::string json="{\"name\":\""+label+"\",\"unique_id\":\""+id+"\",\"object_id\":\""+id+"\",\"default_entity_id\":\""+domain+"."+id+"\",\"state_topic\":\""+state+"\"";
    if(f.binary)json+=",\"payload_on\":\"1\",\"payload_off\":\"0\"";
    if(!f.unit.empty())json+=",\"unit_of_measurement\":\""+f.unit+"\"";
    if(!f.cls.empty())json+=",\"device_class\":\""+f.cls+"\"";
    if(f.diagnostic)json+=",\"entity_category\":\"diagnostic\"";
    else{json+=",\"expire_after\":"+std::to_string((freshness_ms_+999)/1000);if(!f.binary&&!f.unit.empty()&&f.unit!="s")json+=",\"state_class\":\"measurement\"";}
    json+=",\"availability_mode\":\"all\",\"availability\":[{\"topic\":\""+bridge()+"/availability\"},{\"topic\":\""+b+(f.diagnostic?"/diagnostics/seen":"/availability")+"\"}";
    if(f.unsupported&&!stage_candidate_)json+=",{\"topic\":\""+b+"/unsupported\"}";
    if(index==64)json+=",{\"topic\":\""+b+"/diagnostics/time_valid\"}";
    json+="],\"device\":{\"identifiers\":[\""+d+"\"],\"name\":\"JK-BMS "+bridge_id_+" "+std::to_string(address)+"\",\"manufacturer\":\"JK-BMS\",\"model\":\"JK-BMS RS485 (passive)\",\"sw_version\":\"0.0.2\"}}";
    return send(discovery_+"/"+domain+"/"+id+"/config",json,true);
  }
  void observe(const gaszu_wire::Observation &v,uint32_t now){
    if(v.address==0||v.address>=16)return;
    auto &p=packs_[v.address];
    p.latest=v;p.seen=true;p.seen_ms=uptime_ms_;++p.generation;
    if(!p.pending){p.pending=true;p.next_field=0;p.cycle_generation=p.generation;}
    p.last_at.clear();if(clock_){auto t=clock_->utcnow();if(t.is_valid())p.last_at=t.strftime("%Y-%m-%dT%H:%M:%SZ");}
    if(p.last_at=="ERROR")p.last_at.clear();
    // DIAG is emitted immediately on first valid record, then every 10 seconds;
    // timestamp stays unknown before a valid clock reading (not invented).
    if(!p.marked_seen){p.diag_pending=true;p.diag_step=0;}
    freshness_.observe(v.address,now);
  }
  void service(uint8_t a,uint32_t now){
    auto &p=packs_[a];if(!p.seen)return;const auto b=base(a);
    const bool fresh=freshness_.fresh(a,now);
    if(!fresh&&p.online){if(send(b+"/availability","offline",true)){p.online=false;p.diag_pending=true;p.diag_step=0;}return;}
    if(!fresh)p.pending=false;
    if(!p.unsupported_sent){if(send(b+"/unsupported","offline",true))p.unsupported_sent=true;return;}
    if(p.discover<gaszu_wire::field_count){if(discover(a,p.discover))++p.discover;return;}
    if(!p.marked_seen){if(send(b+"/diagnostics/seen","online",true))p.marked_seen=true;return;}
    if(!p.diag_pending&&uptime_ms_-p.diag_ms>=10000u){p.diag_pending=true;p.diag_step=0;}
    if(p.diag_pending){
      const std::string prefix=b+"/diagnostics/";
      bool ok=true;
      switch(p.diag_step){
        case 0:ok=send(prefix+"reason",fresh?(stage_candidate_?"Dane aktualne; status ładowania: profil kandydacki JK02":"Dane aktualne; status ładowania wyłączony do weryfikacji"):"Brak świeżej poprawnej ramki DATA",false);break;
        case 1:
          if(p.last_at.empty())ok=send(prefix+"time_valid","offline",true);
          else ok=send(prefix+"last_data_at",p.last_at,false)&&send(prefix+"time_valid","online",true);
          break;
        case 2:ok=send(prefix+"last_data_age",std::to_string((uptime_ms_-p.seen_ms)/1000),false);break;
      }
      if(ok&&++p.diag_step==3){p.diag_pending=false;p.diag_ms=uptime_ms_;}return;
    }
    if(!p.pending||!fresh)return;
    while(p.next_field<gaszu_wire::telemetry_count&&(!p.latest.present[p.next_field]||
        (p.next_field==38&&uint32_t(now-p.latest.balance_setup_at)>=freshness_ms_)))++p.next_field;
    if(p.next_field<gaszu_wire::telemetry_count){
      const auto i=p.next_field;if(send(b+"/"+gaszu_wire::meta(i).key,p.latest.value(i),false))++p.next_field;return;
    }
    if(!p.online){if(!send(b+"/availability","online",true))return;p.online=true;}
    if(p.cycle_generation!=p.generation){p.next_field=0;p.cycle_generation=p.generation;}else p.pending=false;
  }
  std::string bridge_id_,discovery_;
  uint32_t freshness_ms_=30000,last_byte_ms_=0,last_loop_=0;
  uint64_t uptime_ms_=0;
  gaszu_wire::Freshness freshness_;
  gaszu_wire::Decoder decoder_;
  time::RealTimeClock *clock_=nullptr;
  bool stage_candidate_=false;
  unsigned reset_step_=0,round_robin_=0;
  std::array<Pack,16> packs_{};
};
}
