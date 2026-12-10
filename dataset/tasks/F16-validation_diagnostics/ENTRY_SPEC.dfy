method IB_CheckIntent(left: seq<int>, right: seq<int>, limit: int) returns (valid: bool, position: int)
  requires 0 <= limit
  ensures valid <==> (forall i :: 0 <= i < |left+right| ==> 0 <= (left+right)[i] <= limit)
  ensures valid ==> position == -1
  ensures !valid ==> 0 <= position < |left+right| && ((left+right)[position] < 0 || (left+right)[position] > limit)
{ valid,position := ValidateBatch(left,right,limit); }
