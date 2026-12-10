method Sales(a: seq<int>, b: seq<int>) returns (s: seq<int>)
{
  s := a + b;
}

method Dec(m: map<int, int>, k: int) returns (m2: map<int, int>)
{
  var prior := if k in m then m[k] else 0;
  m2 := m[k := prior - 1];
}

method Remaining(stock: map<int, int>, a: seq<int>, b: seq<int>) returns (left: map<int, int>)
{
  var s := Sales(a, b);
  left := stock;
  var i := 0;
  while i < |s|
  {
    left := Dec(left, s[i]);
    i := i + 1;
  }
}
