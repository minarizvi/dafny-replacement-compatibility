lemma MembersOf(z: seq<int>, x: seq<int>, y: seq<int>)
  requires multiset(z) == multiset(x) + multiset(y)
  ensures forall v :: v in z ==> v in x || v in y
  {
  forall v | v in z
  ensures v in x || v in y
  {
  assert v in multiset(z);
  assert multiset(x)[v] + multiset(y)[v] > 0;
  }
  }
method Split3(xs: seq<int>, p: int) returns (lo: seq<int>, eq: seq<int>, hi: seq<int>)
  ensures multiset(lo) + multiset(eq) + multiset(hi) == multiset(xs)
  ensures forall v :: v in lo ==> v <= p
  ensures forall v :: v in eq ==> v <= p
  ensures forall v :: v in hi ==> v > p
{
  if |xs| == 0 {
    lo, eq, hi := [], [], [];
  } else {
    var l, e, h := Split3(xs[1..], p);
    assert xs == [xs[0]] + xs[1..];
    if xs[0] < p {
      lo, eq, hi := [xs[0]] + l, e, h;
    } else if xs[0] == p {
      lo, eq, hi := l, [xs[0]] + e, h;
    } else {
      lo, eq, hi := l, e, [xs[0]] + h;
    }
  }
}

method Join(x: seq<int>, y: seq<int>) returns (z: seq<int>)
  ensures multiset(z) == multiset(x) + multiset(y)
{
  z := x + y;
}

method Separate(xs: seq<int>, ys: seq<int>, p: int) returns (small: seq<int>, large: seq<int>)
  ensures multiset(small) + multiset(large) == multiset(xs) + multiset(ys)
  ensures forall v :: v in small ==> v <= p
  ensures forall v :: v in large ==> v > p
{
  var lo1, eq1, hi1 := Split3(xs, p);
  var lo2, eq2, hi2 := Split3(ys, p);
  var a := Join(lo1, eq1);
  assert forall v :: v in a ==> v <= p by { MembersOf(a, lo1, eq1); }
  var b := Join(lo2, eq2);
  assert forall v :: v in b ==> v <= p by { MembersOf(b, lo2, eq2); }
  small := Join(a, b);
  assert forall v :: v in small ==> v <= p by { MembersOf(small, a, b); }
  large := Join(hi1, hi2);
  assert forall v :: v in large ==> v > p by { MembersOf(large, hi1, hi2); }
  assert multiset(small) + multiset(large) == (multiset(lo1) + multiset(eq1) + multiset(hi1)) + (multiset(lo2) + multiset(eq2) + multiset(hi2));
}
