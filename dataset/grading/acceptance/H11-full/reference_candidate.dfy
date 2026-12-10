lemma Members(s2: seq<int>, s: seq<int>, x: int)
  requires multiset(s2) == multiset(s) + multiset{x}
  ensures forall v :: v in s2 ==> v in s || v == x
  {
  forall v | v in s2
  ensures v in s || v == x
  {
  assert v in multiset(s2);
  assert multiset(s)[v] + multiset{x}[v] > 0;
  }
  }
method GoesLow(x: int, t: int) returns (b: bool)
  ensures b ==> x <= t
  ensures !b ==> x >= t
{
  b := x < t;
}

method Push(s: seq<int>, x: int) returns (s2: seq<int>)
  ensures multiset(s2) == multiset(s) + multiset{x}
{
  s2 := s + [x];
}

method Bucket(xs: seq<int>, t: int) returns (low: seq<int>, high: seq<int>)
  ensures multiset(low) + multiset(high) == multiset(xs)
  ensures forall v :: v in low ==> v <= t
  ensures forall v :: v in high ==> v >= t
{
  low, high := [], [];
  var i := 0;
  while i < |xs|
    invariant 0 <= i <= |xs|
    invariant multiset(low) + multiset(high) == multiset(xs[..i])
    invariant forall v :: v in low ==> v <= t
    invariant forall v :: v in high ==> v >= t
  {
    assert xs[..i+1] == xs[..i] + [xs[i]];
    var b := GoesLow(xs[i], t);
    ghost var oldLow, oldHigh := low, high;
    if b {
      low := Push(low, xs[i]);
      assert forall v :: v in low ==> v <= t by { Members(low, oldLow, xs[i]); }
    } else {
      high := Push(high, xs[i]);
      assert forall v :: v in high ==> v >= t by { Members(high, oldHigh, xs[i]); }
    }
    i := i + 1;
  }
  assert xs[..|xs|] == xs;
}
