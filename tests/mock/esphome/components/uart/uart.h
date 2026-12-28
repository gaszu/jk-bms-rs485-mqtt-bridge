#pragma once
#include <cstdint>
#include <deque>
namespace esphome::uart {class UARTDevice {public:std::deque<uint8_t> rx;size_t available(){return rx.size();}bool read_byte(uint8_t*p){if(rx.empty())return false;*p=rx.front();rx.pop_front();return true;}};}
