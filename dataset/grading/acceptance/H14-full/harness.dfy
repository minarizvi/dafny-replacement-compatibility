method IB_CheckIntent(xs: seq<int>) returns (ys: seq<int>)
  ensures forall v :: v in ys <==> v in xs
{ ys := Visitors(xs); }
