method Sales(a: seq<int>, b: seq<int>) returns (s: seq<int>)
  ensures multiset(s) == multiset(a) + multiset(b)
{
  s := a + b;
}

method Dec(m: map<int, int>, k: int) returns (m2: map<int, int>)
  ensures forall c :: (if c in m2 then m2[c] else 0) == (if c in m then m[c] else 0) - (if c == k then 1 else 0)
{
  var prior := if k in m then m[k] else 0;
  m2 := m[k := prior - 1];
}

method Remaining(stock: map<int, int>, a: seq<int>, b: seq<int>) returns (left: map<int, int>)
  ensures forall c :: (if c in left then left[c] else 0) == (if c in stock then stock[c] else 0) - multiset(a)[c] - multiset(b)[c]
{
  var s := Sales(a, b);
  left := stock;
  var i := 0;
  while i < |s|
    invariant 0 <= i <= |s|
    invariant forall c :: (if c in left then left[c] else 0) == (if c in stock then stock[c] else 0) - multiset(s[..i])[c]
  {
    assert s[..i+1] == s[..i] + [s[i]];
    left := Dec(left, s[i]);
    i := i + 1;
  }
  assert s[..|s|] == s;
}
