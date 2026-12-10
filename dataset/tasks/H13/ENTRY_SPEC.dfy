method IB_CheckIntent(xs: seq<int>) returns (i: int)
  requires |xs| > 0
  ensures 0 <= i < |xs|
  ensures forall j :: 0 <= j < |xs| ==> xs[j] <= xs[i]
{ i := Leader(xs); }
