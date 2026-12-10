method IB_CheckIntent(xs: seq<int>) returns (out: seq<int>)
  ensures forall v :: multiset(out)[v] == (if v > 0 then multiset(xs)[v] else 0)
{ out := Positives(xs); }
