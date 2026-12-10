method IB_CheckIntent(xs: seq<int>) returns (total: int)
ensures exists ps: seq<int> :: |ps| == |xs|+1 && ps[0] == 0 && ps[|xs|] == total && (forall i :: 0 <= i < |xs| ==> ps[i+1] == ps[i]+xs[i])
{ total := SumBatches(xs); }
