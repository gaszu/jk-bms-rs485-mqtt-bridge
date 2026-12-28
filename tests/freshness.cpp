// SPDX-License-Identifier: MIT
#include "freshness.h"
#include <cassert>
int main(){
  gaszu_wire::Freshness f(10000);
  f.observe(1,100); assert(!f.fresh(1,100));
  f.connected(); f.observe(1,100); f.observe(4,2000);
  assert(f.fresh(1,10099)); assert(!f.fresh(1,10100)); assert(f.fresh(4,10100));
  assert(!f.fresh(0,2000)); assert(!f.fresh(16,2000));
  f.disconnect(); assert(!f.fresh(4,2000)); f.connected(); assert(!f.fresh(4,2001));
  f.observe(15,0xfffffff0u); assert(f.fresh(15,10)); assert(!f.fresh(15,10000));
  f.observe(15,10001); f.invalidate(15); assert(!f.fresh(15,10001));
}
