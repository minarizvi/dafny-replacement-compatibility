method IB_CheckIntent(x: int, y: int) returns (r: int)
  ensures (r < 0 <==> x < y) && (r == 0 <==> x == y) && (r > 0 <==> x > y)
{ r := Compare(x, y); }
