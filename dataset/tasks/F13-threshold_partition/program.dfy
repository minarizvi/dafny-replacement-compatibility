// reference_candidate.dfy

method Classify(xs: seq<int>, cut: int)
    returns (below: seq<int>, above: seq<int>)
{
  if |xs| == 0 {
    below, above := [], [];
  } else {
    var restBelow: seq<int>, restAbove: seq<int> := Classify(xs[1..], cut);
    
    if xs[0] < cut {
      below, above := [xs[0]] + restBelow, restAbove;
    } else {
      below, above := restBelow, [xs[0]] + restAbove;
    }
  }
}

method Join(xs: seq<int>, ys: seq<int>) returns (out: seq<int>)
{
  out := xs + ys;
}

method PartitionBatches(left: seq<int>, right: seq<int>, cut: int)
    returns (below: seq<int>, above: seq<int>)
{
  var lb: seq<int>, la: seq<int> := Classify(left, cut);
  var rb: seq<int>, ra: seq<int> := Classify(right, cut);
  below := Join(lb, rb);
  above := Join(la, ra);
}
