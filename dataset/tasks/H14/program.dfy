method Note(seen: seq<int>, x: int) returns (s2: seq<int>)
{
  if x in seen {
    s2 := seen;
  } else {
    s2 := seen + [x];
  }
}

method Visitors(xs: seq<int>) returns (ys: seq<int>)
{
  ys := [];
  var i := 0;
  while i < |xs|
  {
    ys := Note(ys, xs[i]);
    i := i + 1;
  }
}
