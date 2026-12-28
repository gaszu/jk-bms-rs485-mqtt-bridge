// Host behavioral test of actual adapter, with fake UART, RTC and MQTT API.
#define main wire_regression_main
#include "wire.cpp"
#undef main
#include "reader.h"
int main(int argc,char **){
 using namespace esphome; using namespace esphome::gaszu_rs485_reader;
 mqtt::MQTTClientComponent broker; mqtt::global_mqtt_client=&broker;
 time::RealTimeClock rtc;
 const bool candidate=argc==2;
 Reader r; r.set_stage_candidate(candidate);r.set_bridge_id("bench");r.set_discovery_prefix("homeassistant");r.set_freshness_ms(10000);r.set_time(&rtc);
 auto steps=[&](unsigned n){for(unsigned j=0;j<n;++j){r.loop();++clock_ms;}};
 auto data=[&](int a,bool setup=false){for(auto x:frame(a,setup))r.rx.push_back(x);};
 auto count=[&](std::string t,std::string p){unsigned n=0;for(auto &m:broker.messages)if(m.topic==t&&m.payload==p)++n;return n;};
 std::string bridge="jkbms_bridge/bench";
 auto address=[&](int a){return bridge+"/BMS_"+std::to_string(a);};
 steps(50);assert(count(bridge+"/availability","online")==1);assert(count(address(2)+"/availability","offline")==1);
 for(int a=1;a<=4;++a){data(a,true);data(a);steps(2);}
 steps(220);std::set<std::string> cfg,states;unsigned unsupported=0;
 for(auto&m:broker.messages){if(m.topic.find("/config")!=std::string::npos){assert(m.retain);cfg.insert(m.topic);if(m.payload.find("/unsupported")!=std::string::npos)++unsupported;}
  if(m.topic.find("/BMS_")!=std::string::npos&&!m.retain)states.insert(m.topic);}
 assert(cfg.size()==264&&unsupported==(candidate?0:8));assert(states.size()==(candidate?264:256));
 for(int a=1;a<=4;++a){
  assert(count(address(a)+"/availability","online")==1);
  assert(count(address(a)+"/Switch_Balance","1")==1);
  assert(count(address(a)+"/SOC_pourcentage","55")==1);
  assert(count(address(a)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z")==1);
  assert(count(address(a)+"/unsupported","offline")==1);
  if(candidate){assert(count(address(a)+"/charge_status","0")==1&&count(address(a)+"/charge_status_time","0")==1);}else assert(!states.count(address(a)+"/charge_status")&&!states.count(address(a)+"/charge_status_time"));
 }
 assert(count(address(5)+"/availability","online")==0);
 clock_ms+=9900;data(3);steps(1);clock_ms+=100;steps(32);
 assert(count(address(2)+"/availability","offline")==2);assert(count(address(3)+"/availability","offline")==1);
 broker.connected=false;steps(2);data(3);steps(1);broker.connected=true;steps(50);
 assert(count(bridge+"/availability","online")==2);assert(count(address(3)+"/availability","offline")==2);assert(count(address(3)+"/availability","online")==1);
 const unsigned last_count=count(address(3)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z");rtc.valid=false;data(3);steps(80);broker.fail=true;steps(20);assert(count(address(3)+"/availability","online")==1);
 broker.fail=false;steps(240);assert(count(address(3)+"/availability","online")==2);
 assert(count(address(3)+"/diagnostics/last_data_at","2026-01-01T12:00:00Z")==last_count); // no clock => no fake new timestamp
 assert(count(address(3)+"/diagnostics/time_valid","offline")>=2);
}
