method IB_CheckIntent(xs: seq<int>, t: int) returns (low: seq<int>, high: seq<int>)
  ensures multiset(low) + multiset(high) == multiset(xs)
  ensures forall v :: v in low ==> v <= t
  ensures forall v :: v in high ==> v >= t
{ low, high := Bucket(xs, t); }
