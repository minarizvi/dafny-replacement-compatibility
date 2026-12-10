// reference_candidate.dfy

method Decompose(offset: int, period: int)
    returns (cycle: int, slot: int)
{
  cycle := offset / period;
  slot := offset % period;
}

method Canonicalize(cycle: int, slot: int, period: int)
    returns (q: int, r: int)
{
  q := cycle + slot / period;
  r := slot % period;
}

method NormalizeOffset(offset: int, period: int)
    returns (cycle: int, slot: int)
{
  var rawCycle: int, rawSlot: int := Decompose(offset, period);
  cycle, slot := Canonicalize(rawCycle, rawSlot, period);
}
