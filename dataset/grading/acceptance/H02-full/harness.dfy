method IB_CheckIntent(start: int, delta: int) returns (minute: int)
  ensures minute == (start + delta) % 1440
{ minute := MinuteOfDay(start, delta); }
