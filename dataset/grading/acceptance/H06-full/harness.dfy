method IB_CheckIntent(xs: seq<int>, ys: seq<int>, p: int) returns (small: seq<int>, large: seq<int>)
  ensures multiset(small) + multiset(large) == multiset(xs) + multiset(ys)
  ensures forall v :: v in small ==> v <= p
  ensures forall v :: v in large ==> v > p
{ small, large := Separate(xs, ys, p); }
