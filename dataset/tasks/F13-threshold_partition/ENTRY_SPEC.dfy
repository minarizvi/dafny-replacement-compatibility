method IB_CheckIntent(left: seq<int>, right: seq<int>, cut: int)
  returns (below: seq<int>, above: seq<int>)
  ensures multiset(below) + multiset(above) == multiset(left) + multiset(right)
  ensures forall x :: x in below ==> x < cut
  ensures forall x :: x in above ==> cut <= x
{ below,above := PartitionBatches(left,right,cut); }
