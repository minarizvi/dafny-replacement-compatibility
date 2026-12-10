method Decompose(offset: int, period: int) returns (cycle: int, slot: int)
{
  cycle := offset / period;
  slot := offset % period;
}

method Canonicalize(cycle: int, slot: int, period: int) returns (q: int, r: int)
{
  q := cycle + slot/period;
  r := slot%period;
}

method NormalizeOffset(offset: int, period: int) returns (cycle: int, slot: int)
  requires period > 0
  ensures offset == cycle*period + slot
  ensures 0 <= slot < period
{
  var rawCycle, rawSlot := Decompose(offset,period);
  cycle, slot := Canonicalize(rawCycle,rawSlot,period);
}
