method IB_CheckIntent(left: seq<int>, right: seq<int>) returns (counts: map<int,int>)
  ensures counts.Keys == set i: int | 0 <= i < |left+right| :: (left+right)[i]
  ensures forall key :: key in counts ==> counts[key] == multiset(left+right)[key]
{ counts := Histogram(left,right); }
