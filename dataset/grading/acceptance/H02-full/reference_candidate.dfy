method Split(total: int) returns (h: int, m: int)
  ensures h * 60 + m == total
{
  h := total / 60;
  m := total % 60;
}

method Shift(h: int, m: int, delta: int) returns (h2: int, m2: int)
  ensures h2 * 60 + m2 == h * 60 + m + delta
{
  h2 := h;
  m2 := m + delta;
}

method MinuteOfDay(start: int, delta: int) returns (minute: int)
  ensures minute == (start + delta) % 1440
{
  var h, m := Split(start);
  var h2, m2 := Shift(h, m, delta);
  minute := (h2 * 60 + m2) % 1440;
}
