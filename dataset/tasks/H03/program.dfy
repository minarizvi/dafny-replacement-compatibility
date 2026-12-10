method Gap(x: int, y: int) returns (d: int)
{
  d := x - y;
}

method Clamp(d: int) returns (c: int)
{
  c := if d > 100 then 100 else if d < -100 then -100 else d;
}

method Compare(x: int, y: int) returns (r: int)
{
  var d := Gap(x, y);
  r := Clamp(d);
}
