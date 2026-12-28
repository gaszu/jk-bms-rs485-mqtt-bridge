#pragma once
#include <string>
namespace esphome::time {struct MockTime {bool valid;bool is_valid(){return valid;}std::string strftime(const char*){return "2026-01-01T12:00:00Z";}};class RealTimeClock{public:bool valid=true;MockTime utcnow(){return {valid};}};}
