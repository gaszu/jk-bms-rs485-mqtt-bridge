#pragma once
#include <vector>
#include <string>
namespace esphome::mqtt {struct Message{std::string topic,payload;bool retain;};class MQTTClientComponent {public:bool connected=true;bool fail=false;std::vector<Message> messages;bool is_connected(){return connected;}bool publish(const std::string&t,const std::string&p,uint8_t,bool retain){if(!connected||fail)return false;messages.push_back({t,p,retain});return true;}};inline MQTTClientComponent*global_mqtt_client=nullptr;}
