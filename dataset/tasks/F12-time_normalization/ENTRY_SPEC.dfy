method IB_CheckIntent(offset: int, period: int) returns (cycle: int, slot: int)
  requires period > 0
  ensures offset == cycle*period + slot
  ensures 0 <= slot < period
{ cycle,slot := NormalizeOffset(offset,period); }
