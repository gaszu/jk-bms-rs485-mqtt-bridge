// Host behavioral test of actual adapter, with fake UART, RTC and MQTT API.
#define main wire_regression_main
#include "wire.cpp"
#undef main
#include "reader.h"
#include <iostream>
#include <map>
#include <regex>
int main(int argc,char **){
 using namespace esphome; using namespace esphome::gaszu_rs485_reader;
 mqtt::MQTTClientComponent broker; mqtt::global_mqtt_client=&broker;
 time::RealTimeClock rtc;
 const bool candidate=argc==2;
 Reader r; r.set_stage_candidate(candidate);r.set_bridge_id("gaszu-esp32-bench");r.set_discovery_prefix("homeassistant");r.set_freshness_ms(10000);r.set_setup_freshness_ms(20000);r.set_time(&rtc);
 auto steps=[&](unsigned n){for(unsigned j=0;j<n;++j){r.loop();++clock_ms;}};
 auto data=[&](int a,bool setup=false){for(auto x:frame(a,setup))r.rx.push_back(x);};
 auto count=[&](std::string t,std::string p){unsigned n=0;for(auto &m:broker.messages)if(m.topic==t&&m.payload==p)++n;return n;};
 std::string bridge="jkbms_bridge/gaszu-esp32-bench";
 auto address=[&](int a){return bridge+"/BMS_"+std::to_string(a);};
 steps(100);assert(count(bridge+"/availability","online")==1);assert(count(address(2)+"/availability","offline")==1);
 data(5,true);steps(2); // SETUP alone must never create a phantom BMS
 for(int a=1;a<=4;++a){data(a,true);data(a);steps(2);}
 steps(900);std::set<std::string> cfg,states,object_ids;std::map<std::string,std::string> configs;unsigned unsupported=0;size_t max_config_packet=0;
 for(auto&m:broker.messages){if(m.topic.find("/config")!=std::string::npos){assert(m.retain);
    // All 202 configs per BMS share the user-facing name but retain namespace IDs.
    unsigned match=0;for(int a=1;a<=4;++a){std::string id="jkbms_gaszu-esp32-bench_bms_"+std::to_string(a);if(m.topic.find(id+"_")!=std::string::npos){assert(m.payload.find("\"name\":\"JK-BMS "+std::to_string(a)+"\"")!=std::string::npos);assert(m.payload.find("\"identifiers\":[\""+id+"\"]")!=std::string::npos);++match;}}
    assert(match==1);assert(m.payload.find("JK-BMS gaszu-esp32-bench")==std::string::npos);
    configs[m.topic]=m.payload;
    auto begin=m.topic.find("jkbms_gaszu-esp32-bench_bms_");assert(begin!=std::string::npos);
    auto end=m.topic.rfind("/config");auto unique=m.topic.substr(begin,end-begin);
    auto tail=unique.substr(std::string("jkbms_gaszu-esp32-bench_bms_").size());
    auto shortened="jkbms_bms_"+tail.substr(0,2)+gaszu_wire::english_slug(tail.substr(2));
    const std::string domain=m.topic.find("/binary_sensor/")!=std::string::npos?"binary_sensor":"sensor";
    assert(std::regex_match(shortened,std::regex("[a-z0-9_]+")));assert(object_ids.insert(domain+"."+shortened).second);
    assert(m.payload.find("\"unique_id\":\""+unique+"\"")!=std::string::npos);
    assert(m.payload.find("\"object_id\":\""+shortened+"\"")!=std::string::npos);
    assert(m.payload.find("\"default_entity_id\":\""+domain+"."+shortened+"\"")!=std::string::npos);max_config_packet=std::max(max_config_packet,m.payload.size()+m.topic.size());assert(m.payload.size()+m.topic.size()<2048);assert(m.payload.find("command_topic")==std::string::npos);cfg.insert(m.topic);if(m.payload.find("/unsupported")!=std::string::npos)++unsupported;}
  if(m.topic.find("/BMS_")!=std::string::npos&&!m.retain)states.insert(m.topic);}
 assert(cfg.size()==808&&object_ids.size()==808&&unsupported==(candidate?0:8));assert(states.size()==(candidate?808:800));
 unsigned original=0;for(auto &topic:cfg)if(topic.find("_setting_")==std::string::npos&&topic.find("_data_")==std::string::npos)++original;
 // Original diagnostic IDs contain last_data_at/age and must be counted too.
 unsigned old_diag=0;for(auto &topic:cfg)if(topic.find("_diag_last_data_")!=std::string::npos)++old_diag;
 assert(original+old_diag==264);
 auto check=[&](int a,const std::string&domain,const std::string&suffix,const std::string&state){
   std::string uid="jkbms_gaszu-esp32-bench_bms_"+std::to_string(a)+suffix;
   auto topic="homeassistant/"+domain+"/"+uid+"/config";
   assert(configs.count(topic));const auto &json=configs.at(topic);
   assert(json.find("\"state_topic\":\""+state+"\"")!=std::string::npos);
 };
 for(int a=1;a<=4;++a){
   for(unsigned i=0;i<gaszu_wire::field_count;++i){auto f=gaszu_wire::meta(i);auto key=f.key;for(char &c:key)if(c>='A'&&c<='Z')c=char(c+('a'-'A'));check(a,f.binary?"binary_sensor":"sensor",(f.diagnostic?"_diag_":"_")+key,address(a)+(f.diagnostic?"/diagnostics/":"/")+f.key);}
   for(auto &f:gaszu_wire::data_fields)check(a,f.binary?"binary_sensor":"sensor",std::string("_data_")+f.key,address(a)+"/data/"+f.key);
   for(auto &f:gaszu_wire::setup_fields)check(a,f.binary?"binary_sensor":"sensor",std::string("_setting_")+f.key,address(a)+"/settings/"+f.key);
   for(auto key:{"reason","last_setup_at","last_setup_age"})check(a,"sensor",std::string("_setting_diag_")+key,address(a)+"/settings/diagnostics/"+key);
 }
 assert(configs.at("homeassistant/binary_sensor/jkbms_gaszu-esp32-bench_bms_1_balance_action/config").find("\"default_entity_id\":\"binary_sensor.jkbms_bms_1_balancing\"")!=std::string::npos);
 for(int a=1;a<=4;++a){
   for(int i=1;i<=16;++i){
     auto c=configs.at("homeassistant/sensor/jkbms_gaszu-esp32-bench_bms_"+std::to_string(a)+"_cell_"+std::to_string(i)+"_volt/config");
     assert(c.find("\"suggested_display_precision\":3")!=std::string::npos);
     assert(c.find("\"name\":\"Cell voltage "+std::to_string(i)+"\"")!=std::string::npos);
   }
   for(auto field:{"cell_voltage_min_value","cell_voltage_max_value","cell_voltage_delta","cell_voltage_average","data_pack_voltage_precise","data_reported_cell_average","data_reported_cell_delta"}){
     auto c=configs.at("homeassistant/sensor/jkbms_gaszu-esp32-bench_bms_"+std::to_string(a)+"_"+field+"/config");
     assert(c.find("\"suggested_display_precision\":3")!=std::string::npos);
   }
   for(const auto &n:gaszu_wire::english_names){
     auto id="jkbms_gaszu-esp32-bench_bms_"+std::to_string(a)+"_"+n.legacy+"/config";
     auto topic="homeassistant/sensor/"+id;
     if(!configs.count(topic))topic="homeassistant/binary_sensor/"+id;
     auto c=configs.at(topic);assert(c.find("\"name\":\""+std::string(n.label)+"\"")!=std::string::npos);
     assert(c.find("\"object_id\":\"jkbms_bms_"+std::to_string(a)+"_"+n.slug+"\"")!=std::string::npos);
   }
 }
 std::cout << "MQTT discovery definitions " << cfg.size() << "; max topic+payload " << max_config_packet << " B\n";
 for(int a=1;a<=4;++a)for(unsigned i=0;i<gaszu_wire::field_count;++i){auto f=gaszu_wire::meta(i);auto key=f.key;for(char &c:key)if(c>='A'&&c<='Z')c=char(c+('a'-'A'));auto id="jkbms_gaszu-esp32-bench_bms_"+std::to_string(a)+(f.diagnostic?"_diag_":"_")+key;assert(cfg.count("homeassistant/"+std::string(f.binary?"binary_sensor":"sensor")+"/"+id+"/config"));}
 for(int a=1;a<=4;++a){
  assert(count(address(a)+"/availability","online")==1);
  assert(count(address(a)+"/Switch_Balance","1")==1);
  assert(count(address(a)+"/SOC_pourcentage","55")==1);
  assert(count(address(a)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z")==1);
  assert(count(address(a)+"/unsupported","offline")==1);
  assert(count(address(a)+"/settings/availability","online")==1);
  assert(count(address(a)+"/settings/balanen","1")==1);
  assert(count(address(a)+"/settings/balanen/availability","online")==1);
  assert(count(address(a)+"/data/alarm_cell_overvoltage","0")==1);
  if(candidate){assert(count(address(a)+"/charge_status","0")==1&&count(address(a)+"/charge_status_time","0")==1);}else assert(!states.count(address(a)+"/charge_status")&&!states.count(address(a)+"/charge_status_time"));
 }
 assert(count(address(5)+"/availability","online")==0);assert(count(address(5)+"/settings/availability","online")==0);
 clock_ms+=9900;data(3);steps(1);clock_ms+=100;steps(400);
 assert(count(address(2)+"/availability","offline")==2);assert(count(address(3)+"/availability","offline")==1);
 assert(count(address(2)+"/settings/availability","offline")==1); // data stale, SETUP independently still fresh
 // Renew DATA only, allow SETUP to expire separately.
 clock_ms+=10000;data(3);steps(400);assert(count(address(3)+"/settings/availability","offline")==2);assert(count(address(3)+"/availability","online")>=1);
 // New SETUP makes settings available, without requiring new DATA.
 data(3,true);steps(400);assert(count(address(3)+"/settings/availability","online")==2);
 // A documented setting receives invalid enum: only it goes unavailable.
 auto setting=frame(3,true);setting[11+126]=3;unsigned sum=0;for(unsigned i=0;i<299;++i)sum+=setting[11+i];setting[310]=uint8_t(sum);
 for(auto b:setting)r.rx.push_back(b);
 steps(400);assert(count(address(3)+"/settings/balanen/availability","offline")>=1);assert(count(address(3)+"/settings/availability","online")==2);
 const unsigned prior_data_online=count(address(3)+"/availability","online");
 const unsigned prior_settings_offline=count(address(3)+"/settings/availability","offline");
 broker.connected=false;steps(2);data(3);steps(1);broker.connected=true;steps(100);
 assert(count(bridge+"/availability","online")==2);assert(count(address(3)+"/settings/availability","offline")==prior_settings_offline+1);assert(count(address(3)+"/availability","online")==prior_data_online);
 const unsigned last_count=count(address(3)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z");rtc.valid=false;data(3);steps(80);broker.fail=true;steps(20);assert(count(address(3)+"/availability","online")==prior_data_online);
 broker.fail=false;steps(900);assert(count(address(3)+"/availability","online")==prior_data_online+1);
 assert(count(address(3)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z")==last_count); // no clock => no fake new timestamp
 assert(count(address(3)+"/diagnostics/time_valid","offline")>=2);
 // A second bridge can have the same display name, but never the same device
 // identifier or discovery object. Independently instantiate its mock reader.
 Reader other;other.set_bridge_id("another-bridge");other.set_entity_id_prefix("jkbms_second");other.set_discovery_prefix("homeassistant");other.set_freshness_ms(10000);other.set_setup_freshness_ms(20000);
 for(unsigned i=0;i<100;++i){other.loop();++clock_ms;}for(auto x:frame(1,true))other.rx.push_back(x);for(auto x:frame(1))other.rx.push_back(x);
 for(unsigned i=0;i<1000;++i){other.loop();++clock_ms;}
 unsigned other_count=0;for(auto&m:broker.messages)if(m.topic.find("/config")!=std::string::npos&&m.topic.find("jkbms_another-bridge_bms_1_")!=std::string::npos){assert(m.payload.find("\"name\":\"JK-BMS 1\"")!=std::string::npos);assert(m.payload.find("\"identifiers\":[\"jkbms_another-bridge_bms_1\"]")!=std::string::npos);
 auto start=m.topic.find("jkbms_another-bridge_bms_1_");auto suffix=m.topic.substr(start+std::string("jkbms_another-bridge_bms_1_").size());suffix.resize(suffix.size()-7);
 const auto short_id="jkbms_second_bms_1_"+gaszu_wire::english_slug(suffix);assert(m.payload.find("\"object_id\":\""+short_id+"\"")!=std::string::npos);++other_count;}
 assert(other_count==202);
}
