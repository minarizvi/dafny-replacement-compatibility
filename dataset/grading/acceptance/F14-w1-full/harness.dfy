method IB_CheckIntent(loads: seq<int>) returns (updated: seq<int>, first: int, second: int)
  requires 0 < |loads|
  requires forall i :: 0 <= i < |loads| ==> 0 <= loads[i]
  ensures 0 <= first < |loads| && 0 <= second < |loads|
  ensures forall i :: 0 <= i < |loads| ==> loads[first] <= loads[i]
  ensures forall i :: 0 <= i < |loads| ==> loads[second]+(if second == first then 1 else 0) <= loads[i]+(if i == first then 1 else 0)
  ensures |updated| == |loads|
  ensures forall i :: 0 <= i < |loads| ==> updated[i] == loads[i]+(if i == first then 1 else 0)+(if i == second then 1 else 0)
{ updated,first,second := AssignTwo(loads); }
