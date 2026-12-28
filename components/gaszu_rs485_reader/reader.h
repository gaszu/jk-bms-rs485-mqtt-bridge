// SPDX-License-Identifier: MIT
#pragma once
#include "esphome/core/component.h"
#include "esphome/core/hal.h"
#include "esphome/components/uart/uart.h"
#include "esphome/components/mqtt/mqtt_client.h"
#include "esphome/components/time/real_time_clock.h"
#include "freshness.h"
#include "wire_decoder.h"
#include "entity_presentation.h"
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
  void set_entity_id_prefix(std::string prefix){entity_id_prefix_=std::move(prefix);}
  void set_discovery_prefix(std::string prefix){discovery_=std::move(prefix);}
  void set_freshness_ms(uint32_t ms){freshness_ms_=ms; freshness_=gaszu_wire::Freshness(ms);}
  void set_setup_freshness_ms(uint32_t ms){setup_freshness_ms_=ms;}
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
      if(reset_step_<96){const uint8_t address=uint8_t(reset_step_/6);
        const char *suffixes[]={"/availability","/diagnostics/seen","/diagnostics/time_valid","/settings/availability","/settings/seen","/settings/time_valid"};
        const std::string topic=base(address)+suffixes[reset_step_%6];
        if(send(topic,"offline",true))++reset_step_;
      } else if(send(bridge()+"/availability","online",true)) {freshness_.connected();decoder_.reset();}
    }
    if(uint32_t(now-last_byte_ms_)>=250u)decoder_.reset_framing();
    decoder_.expire_setup(now,setup_freshness_ms_);
    for (unsigned n=0;n<512 && available();++n) {
      uint8_t byte=0;if(!read_byte(&byte))break;last_byte_ms_=now;
      decoder_.feed(byte,now,setup_freshness_ms_,[&](const gaszu_wire::Observation &value){
        if(freshness_.ready()) observe(value,now);
      },[&](const gaszu_wire::SettingsObservation &value){
        if(freshness_.ready()) observe_setup(value);
      });
    }
    if(!freshness_.ready())return;
    // Publish at most a small bounded batch per loop. Pack queues hold only
    // their newest observation, never replay older measurements after delay.
    unsigned work=0;
    for(unsigned n=0;n<15&&work<4;++n){round_robin_=(round_robin_%15)+1;if(packs_[round_robin_].seen){service(uint8_t(round_robin_),now);++work;}}
  }
 private:
  static constexpr unsigned total_fields=gaszu_wire::field_count+gaszu_wire::data_field_count+gaszu_wire::setup_field_count+3;
  enum Validity:uint8_t {unknown,offline,online};
  struct Pack {
    gaszu_wire::Observation latest{};
    uint64_t seen_ms=0,diag_ms=0;
    uint32_t generation=0, cycle_generation=0;
    std::string last_at;
    unsigned discover=0,next_field=0,diag_step=0;
    bool seen=false,marked_seen=false,online=false,pending=false,unsupported_sent=false,diag_pending=false;
    gaszu_wire::SettingsObservation settings{};
    std::array<Validity,gaszu_wire::data_field_count> data_valid{};
    std::array<Validity,gaszu_wire::setup_field_count> setup_validity{};
    uint64_t setup_seen_ms=0,setup_diag_ms=0;
    uint32_t setup_generation=0,setup_cycle=0;
    std::string last_setup_at;
    unsigned next_setup=0,setup_diag_step=0,service_flip=0;
    bool setup_seen=false,setup_valid=false,setup_online=false,setup_marked_seen=false,setup_pending=false,setup_diag_pending=false;
  };
  std::string bridge() const{return "jkbms_bridge/"+bridge_id_;}
  std::string base(uint8_t a) const{return bridge()+"/BMS_"+std::to_string(a);}
  std::string device(uint8_t a) const{return "jkbms_"+bridge_id_+"_bms_"+std::to_string(a);}
  // Discovery identity remains bridge-namespaced; only the initial HA object
  // ID suggestion is shortened. The registry owns existing entity IDs.
  std::string entity_object(uint8_t a) const{return entity_id_prefix_+"_bms_"+std::to_string(a);}
  static std::string lowercase(std::string s){for(char &c:s)if(c>='A'&&c<='Z')c=char(c+('a'-'A'));return s;}
  bool send(const std::string &topic,const std::string &value,bool retain) {
    auto *c=mqtt::global_mqtt_client;
    return c && c->is_connected() && c->publish(topic,value,retain?1:0,retain);
  }
  bool discover(uint8_t address,unsigned index){
    const auto f=gaszu_wire::meta(index);const auto b=base(address),d=device(address);
    const std::string suffix=(f.diagnostic?"_diag_":"_")+lowercase(f.key);
    const auto id=d+suffix,object=entity_object(address)+(f.diagnostic?"_diag_":"_")+gaszu_wire::english_slug(lowercase(f.key));
    const std::string domain=f.binary?"binary_sensor":"sensor";
    const std::string state=b+(f.diagnostic?"/diagnostics/":"/")+f.key;
    const std::string label=gaszu_wire::english_label(index,lowercase(f.key));
    std::string json="{\"name\":\""+label+"\",\"unique_id\":\""+id+"\",\"object_id\":\""+object+"\",\"default_entity_id\":\""+domain+"."+object+"\",\"state_topic\":\""+state+"\"";
    if(f.binary)json+=",\"payload_on\":\"1\",\"payload_off\":\"0\"";
    if(!f.unit.empty())json+=",\"unit_of_measurement\":\""+f.unit+"\"";
    if(!f.binary&&f.decimals>0)json+=",\"suggested_display_precision\":"+std::to_string(f.decimals);
    if(!f.cls.empty())json+=",\"device_class\":\""+f.cls+"\"";
    if(f.diagnostic)json+=",\"entity_category\":\"diagnostic\"";
    else{json+=",\"expire_after\":"+std::to_string((freshness_ms_+999)/1000);if(!f.binary&&!f.unit.empty()&&f.unit!="s")json+=",\"state_class\":\"measurement\"";}
    json+=",\"availability_mode\":\"all\",\"availability\":[{\"topic\":\""+bridge()+"/availability\"},{\"topic\":\""+b+(f.diagnostic?"/diagnostics/seen":"/availability")+"\"}";
    if(f.unsupported&&!stage_candidate_)json+=",{\"topic\":\""+b+"/unsupported\"}";
    if(index==64)json+=",{\"topic\":\""+b+"/diagnostics/time_valid\"}";
    json+="],\"device\":{\"identifiers\":[\""+d+"\"],\"name\":\"JK-BMS "+std::to_string(address)+"\",\"manufacturer\":\"JK-BMS\",\"model\":\"JK-BMS RS485 (passive)\",\"sw_version\":\"0.1.3\"}}";
    return send(discovery_+"/"+domain+"/"+id+"/config",json,true);
  }
  // Additional fields have their own diagnostic entity IDs and per-field
  // availability. This leaves all original 66 identity keys untouched.
  bool discover_extended(uint8_t a,unsigned idx){
    const auto b=base(a),d=device(a);
    bool setting=false,diag=false,binary=false;unsigned diagnostic=0;
    std::string key,label,unit;unsigned decimals=0;
    if(idx<gaszu_wire::data_field_count){const auto &f=gaszu_wire::data_fields[idx];key=f.key;label=f.label;unit=f.unit;binary=f.binary;decimals=f.decimals;}
    else if((idx-=gaszu_wire::data_field_count)<gaszu_wire::setup_field_count){setting=true;const auto &f=gaszu_wire::setup_fields[idx];key=f.key;label=f.label;unit=f.unit;binary=f.binary;decimals=f.decimals;}
    else {setting=true;diag=true;diagnostic=idx-gaszu_wire::setup_field_count;
      const char *keys[]={"reason","last_setup_at","last_setup_age"};const char *labels[]={"BMS settings status","Last valid SETUP","SETUP age"};
      if(diagnostic>=3)return false;
      key=keys[diagnostic];label=labels[diagnostic];if(diagnostic==2)unit="s";
    }
    const std::string group=setting?"settings":"data",domain=binary?"binary_sensor":"sensor";
    const std::string suffix=std::string(setting?"_setting_":"_data_")+(diag?"diag_":"")+key;
    const auto id=d+suffix,object=entity_object(a)+"_"+gaszu_wire::english_slug(suffix.substr(1));
    label=gaszu_wire::english_name(suffix.substr(1),label);
    const auto topic=b+"/"+group+"/"+(diag?"diagnostics/":"")+key;
    std::string j="{\"name\":\""+label+"\",\"unique_id\":\""+id+"\",\"object_id\":\""+object+"\",\"default_entity_id\":\""+domain+"."+object+"\",\"state_topic\":\""+topic+"\",\"entity_category\":\"diagnostic\"";
    if(binary)j+=",\"payload_on\":\"1\",\"payload_off\":\"0\"";
    if(!unit.empty())j+=",\"unit_of_measurement\":\""+unit+"\"";
    if(!binary&&decimals>0)j+=",\"suggested_display_precision\":"+std::to_string(decimals);
    if(diag&&diagnostic==1)j+=",\"device_class\":\"timestamp\"";
    if(!diag)j+=",\"expire_after\":"+std::to_string(((setting?setup_freshness_ms_:freshness_ms_)+999)/1000);
    j+=",\"availability_mode\":\"all\",\"availability\":[{\"topic\":\""+bridge()+"/availability\"},{\"topic\":\""+b+(setting?(diag?"/diagnostics/seen":"/settings/availability"):"/availability")+"\"}";
    if(!diag)j+=",{\"topic\":\""+topic+"/availability\"}";
    if(diag&&diagnostic>0)j+=",{\"topic\":\""+b+"/settings/seen\"}";
    if(diag&&diagnostic==1)j+=",{\"topic\":\""+b+"/settings/time_valid\"}";
    j+="],\"device\":{\"identifiers\":[\""+d+"\"],\"name\":\"JK-BMS "+std::to_string(a)+"\",\"manufacturer\":\"JK-BMS\",\"model\":\"JK-BMS RS485 (passive)\",\"sw_version\":\"0.1.3\"}}";
    return send(discovery_+"/"+domain+"/"+id+"/config",j,true);
  }
  std::string utc_timestamp(){
    if(!clock_)return {};
    auto t=clock_->utcnow();if(!t.is_valid())return {};
    auto s=t.strftime("%Y-%m-%dT%H:%M:%SZ");return s=="ERROR"?std::string{}:s;
  }
  void observe_setup(const gaszu_wire::SettingsObservation &v){
    if(v.address==0||v.address>=16)return;
    auto &p=packs_[v.address];
    if(!v.valid){p.setup_valid=false;p.setup_pending=false;p.setup_diag_pending=true;p.setup_diag_step=0;return;}
    p.settings=v;p.setup_seen=true;p.setup_valid=true;p.setup_seen_ms=uptime_ms_;++p.setup_generation;p.last_setup_at=utc_timestamp();
    if(!p.setup_pending){p.setup_pending=true;p.next_setup=0;p.setup_cycle=p.setup_generation;}
    if(!p.setup_marked_seen){p.setup_diag_pending=true;p.setup_diag_step=0;}
  }
  template<size_t N> bool send_extra(const std::string &topic,size_t i,const gaszu_wire::ExtraField &f,
      const gaszu_wire::ExtraValues<N>&values,std::array<Validity,N>&flags){
    const auto t=topic+"/"+f.key;
    if(!values.present[i]){
      if(flags[i]!=offline){if(!send(t+"/availability","offline",true))return false;flags[i]=offline;}
      return true;
    }
    if(!send(t,values.value(i,f),false))return false;
    if(flags[i]!=online){if(!send(t+"/availability","online",true))return false;flags[i]=online;}
    return true;
  }
  bool service_setup(uint8_t a,Pack &p,uint32_t now){
    const auto b=base(a)+"/settings";
    const bool fresh=p.setup_seen&&p.setup_valid&&uint32_t(now-p.settings.at)<setup_freshness_ms_;
    if(!fresh&&p.setup_online){if(send(b+"/availability","offline",true)){p.setup_online=false;p.setup_diag_pending=true;p.setup_diag_step=0;}return true;}
    if(!fresh){p.setup_pending=false;if(p.setup_seen&&p.setup_valid){p.setup_valid=false;p.setup_diag_pending=true;p.setup_diag_step=0;}}
    if(p.setup_seen&&!p.setup_marked_seen){if(send(b+"/seen","online",true))p.setup_marked_seen=true;return true;}
    if(!p.setup_diag_pending&&uptime_ms_-p.setup_diag_ms>=10000u){p.setup_diag_pending=true;p.setup_diag_step=0;}
    if(p.setup_diag_pending){bool ok=true;const auto prefix=b+"/diagnostics/";
      switch(p.setup_diag_step){
        case 0:ok=send(prefix+"reason",fresh?"Settings current (passive SETUP)":p.setup_seen?"No fresh valid SETUP":"No valid SETUP frame observed",false);break;
        case 1:if(p.last_setup_at.empty())ok=send(b+"/time_valid","offline",true);else ok=send(prefix+"last_setup_at",p.last_setup_at,false)&&send(b+"/time_valid","online",true);break;
        case 2:if(p.setup_seen)ok=send(prefix+"last_setup_age",std::to_string((uptime_ms_-p.setup_seen_ms)/1000),false);break;
      }
      if(ok&&++p.setup_diag_step==3){p.setup_diag_pending=false;p.setup_diag_ms=uptime_ms_;}return true;
    }
    if(!p.setup_pending||!fresh)return false;
    if(p.next_setup<gaszu_wire::setup_field_count){const auto i=p.next_setup;
      if(send_extra(b,i,gaszu_wire::setup_fields[i],p.settings.values,p.setup_validity))++p.next_setup;
      return true;}
    if(!p.setup_online){if(!send(b+"/availability","online",true))return true;p.setup_online=true;}
    if(p.setup_cycle!=p.setup_generation){p.next_setup=0;p.setup_cycle=p.setup_generation;}else p.setup_pending=false;
    return true;
  }
  void observe(const gaszu_wire::Observation &v,uint32_t now){
    if(v.address==0||v.address>=16)return;
    auto &p=packs_[v.address];
    p.latest=v;p.seen=true;p.seen_ms=uptime_ms_;++p.generation;
    if(!p.pending){p.pending=true;p.next_field=0;p.cycle_generation=p.generation;}
    p.last_at=utc_timestamp();
    // DIAG is emitted immediately on first valid record, then every 10 seconds;
    // timestamp stays unknown before a valid clock reading (not invented).
    if(!p.marked_seen){p.diag_pending=true;p.diag_step=0;p.setup_diag_pending=true;p.setup_diag_step=0;}
    freshness_.observe(v.address,now);
  }
  void service(uint8_t a,uint32_t now){
    auto &p=packs_[a];if(!p.seen)return;const auto b=base(a);
    const bool fresh=freshness_.fresh(a,now);
    if(!fresh&&p.online){if(send(b+"/availability","offline",true)){p.online=false;p.diag_pending=true;p.diag_step=0;}return;}
    if(!fresh)p.pending=false;
    if(!p.unsupported_sent){if(send(b+"/unsupported","offline",true))p.unsupported_sent=true;return;}
    if(p.discover<total_fields){bool ok=p.discover<gaszu_wire::field_count?discover(a,p.discover):discover_extended(a,p.discover-gaszu_wire::field_count);if(ok)++p.discover;return;}
    if(!p.marked_seen){if(send(b+"/diagnostics/seen","online",true))p.marked_seen=true;return;}
    if(!p.diag_pending&&uptime_ms_-p.diag_ms>=10000u){p.diag_pending=true;p.diag_step=0;}
    if(p.diag_pending){
      const std::string prefix=b+"/diagnostics/";
      bool ok=true;
      switch(p.diag_step){
        case 0:ok=send(prefix+"reason",fresh?(stage_candidate_?"DATA current; charging status: candidate JK02 profile":"DATA current; charging status disabled pending verification"):"No fresh valid DATA",false);break;
        case 1:
          if(p.last_at.empty())ok=send(prefix+"time_valid","offline",true);
          else ok=send(prefix+"last_data_at",p.last_at,false)&&send(prefix+"time_valid","online",true);
          break;
        case 2:ok=send(prefix+"last_data_age",std::to_string((uptime_ms_-p.seen_ms)/1000),false);break;
      }
      if(ok&&++p.diag_step==3){p.diag_pending=false;p.diag_ms=uptime_ms_;}return;
    }
    // Do not let lost SETUP be hidden behind queued DATA. Independent
    // setup service gets a fair slice while DATA still refreshes existing entities.
    if((!p.pending||!fresh||p.service_flip++%3==0||
        (p.setup_online&&(!p.setup_valid||uint32_t(now-p.settings.at)>=setup_freshness_ms_)))&&service_setup(a,p,now))return;
    if(!p.pending||!fresh)return;
    while(p.next_field<gaszu_wire::telemetry_count&&(!p.latest.present[p.next_field]||
        (p.next_field==38&&uint32_t(now-p.latest.balance_setup_at)>=setup_freshness_ms_)))++p.next_field;
    if(p.next_field<gaszu_wire::telemetry_count){
      const auto i=p.next_field;if(send(b+"/"+gaszu_wire::meta(i).key,p.latest.value(i),false))++p.next_field;return;
    }
    if(p.next_field<gaszu_wire::telemetry_count+gaszu_wire::data_field_count){
      const auto i=p.next_field-gaszu_wire::telemetry_count;
      if(send_extra(b+"/data",i,gaszu_wire::data_fields[i],p.latest.extras,p.data_valid))++p.next_field;
      return;
    }
    if(!p.online){if(!send(b+"/availability","online",true))return;p.online=true;}
    if(p.cycle_generation!=p.generation){p.next_field=0;p.cycle_generation=p.generation;}else p.pending=false;
  }
  std::string bridge_id_,discovery_,entity_id_prefix_="jkbms";
  uint32_t freshness_ms_=30000,setup_freshness_ms_=60000,last_byte_ms_=0,last_loop_=0;
  uint64_t uptime_ms_=0;
  gaszu_wire::Freshness freshness_;
  gaszu_wire::Decoder decoder_;
  time::RealTimeClock *clock_=nullptr;
  bool stage_candidate_=false;
  unsigned reset_step_=0,round_robin_=0;
  std::array<Pack,16> packs_{};
};
}
