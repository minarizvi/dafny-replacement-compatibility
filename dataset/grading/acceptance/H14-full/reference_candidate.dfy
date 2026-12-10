method Note(seen: seq<int>, x: int) returns (s2: seq<int>)
  ensures forall v :: v in s2 <==> v in seen || v == x
{
  if x in seen {
    s2 := seen;
  } else {
    s2 := seen + [x];
  }
}

method Visitors(xs: seq<int>) returns (ys: seq<int>)
  ensures forall v :: v in ys <==> v in xs
{
  ys := [];
  var i := 0;
  while i < |xs|
    invariant 0 <= i <= |xs|
    invariant forall v :: v in ys <==> v in xs[..i]
  {
    assert xs[..i+1] == xs[..i] + [xs[i]];
    ys := Note(ys, xs[i]);
    i := i + 1;
  }
  assert xs[..|xs|] == xs;
}
