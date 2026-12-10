method Classify(xs: seq<int>, cut: int) returns (below: seq<int>, above: seq<int>)
  ensures multiset(below) + multiset(above) == multiset(xs)
  ensures forall x :: x in below ==> x < cut
  ensures forall x :: x in above ==> cut <= x
  decreases |xs|
{
  if |xs| == 0 {
    below, above := [], [];
  } else {
    var restBelow, restAbove := Classify(xs[1..],cut);
    assert xs == [xs[0]] + xs[1..];
    if xs[0] < cut {
      below, above := [xs[0]] + restBelow, restAbove;
    } else {
      below, above := restBelow, [xs[0]] + restAbove;
    }
  }
}

method Join(xs: seq<int>, ys: seq<int>) returns (out: seq<int>)
  ensures multiset(out) == multiset(xs) + multiset(ys)
  ensures forall x :: x in out <==> x in xs || x in ys
  ensures out == xs+ys
{
  out := xs + ys;
}

method PartitionBatches(left: seq<int>, right: seq<int>, cut: int)
  returns (below: seq<int>, above: seq<int>)
  ensures multiset(below) + multiset(above) == multiset(left) + multiset(right)
  ensures forall x :: x in below ==> x < cut
  ensures forall x :: x in above ==> cut <= x
{
  var lb, la := Classify(left,cut);
  var rb, ra := Classify(right,cut);
  below := Join(lb,rb);
  above := Join(la,ra);
}
