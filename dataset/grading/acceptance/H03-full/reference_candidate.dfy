method Gap(x: int, y: int) returns (d: int)
  ensures d < 0 <==> x < y
  ensures d == 0 <==> x == y
{
  d := x - y;
}

method Clamp(d: int) returns (c: int)
  ensures c < 0 <==> d < 0
  ensures c == 0 <==> d == 0
{
  c := if d > 100 then 100 else if d < -100 then -100 else d;
}

method Compare(x: int, y: int) returns (r: int)
  ensures (r < 0 <==> x < y) && (r == 0 <==> x == y) && (r > 0 <==> x > y)
{
  var d := Gap(x, y);
  r := Clamp(d);
}
