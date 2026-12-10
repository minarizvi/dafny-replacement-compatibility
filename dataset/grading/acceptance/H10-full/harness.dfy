method IB_CheckIntent(xs: seq<int>, v: int) returns (ys: seq<int>)
  requires forall i, j :: 0 <= i < j < |xs| ==> xs[i] <= xs[j]
  ensures forall i, j :: 0 <= i < j < |ys| ==> ys[i] <= ys[j]
  ensures multiset(ys) == multiset(xs) + multiset{v}
{ ys := Insert(xs, v); }
