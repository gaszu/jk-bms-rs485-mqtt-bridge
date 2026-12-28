// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cstdint>
namespace gaszu_wire {
// No old measurement may become valid again merely because MQTT reconnects.
// Unsigned subtraction tolerates millis() rollover; timeout is below 2^31.
class Freshness {
 public:
  explicit Freshness(uint32_t timeout=30000): timeout_(timeout) {}
  void disconnect(){ ready_=false; seen_.fill(false); }
  void connected(){ disconnect(); ready_=true; }
  bool ready() const { return ready_; }
  void observe(uint8_t a, uint32_t now){if(ready_ && a<16){seen_[a]=true; last_[a]=now;}}
  bool fresh(uint8_t a,uint32_t now) const {return ready_ && a<16 && seen_[a] && uint32_t(now-last_[a])<timeout_;}
  void invalidate(uint8_t a){if(a<16)seen_[a]=false;}
 private:
  bool ready_=false;
  uint32_t timeout_;
  std::array<bool,16> seen_{};
  std::array<uint32_t,16> last_{};
};
}
