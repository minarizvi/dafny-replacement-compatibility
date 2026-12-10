method IB_CheckIntent(left: seq<int>, right: seq<int>) returns (out: seq<int>)
ensures forall x :: x in out <==> x in left || x in right
ensures forall i,j :: 0 <= i < j < |out| ==> out[i] != out[j]
{ out := CombineUnique(left, right); }
