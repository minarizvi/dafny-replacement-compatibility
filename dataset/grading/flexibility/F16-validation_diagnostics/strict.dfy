method InvalidPositions(values: seq<int>, limit: int) returns (bad: set<int>)
  requires 0 <= limit
  ensures bad == set i: int | 0 <= i < |values| && (values[i] < 0 || values[i] > limit)
{
  bad := {};
  for i := 0 to |values|
    invariant bad == set j: int | 0 <= j < i && (values[j] < 0 || values[j] > limit)
  {
    if values[i] < 0 || values[i] > limit { bad := bad+{i}; }
  }
}

method PickDiagnostic(bad: set<int>) returns (position: int)
  requires bad != {}
  ensures position in bad
  ensures forall x :: x in bad ==> position <= x
{
  position :| position in bad;
  var remaining := bad;
  while remaining != {}
    invariant remaining <= bad
    invariant position in bad
    invariant forall x :: x in bad-remaining ==> position <= x
    decreases |remaining|
  {
    var item :| item in remaining;
    ghost var previous := remaining;
    ghost var oldBest := position;
    remaining := remaining-{item};
    if item < position { position := item; }
    forall x | x in bad-remaining
      ensures position <= x
    {
      if x != item {
        assert x in bad-previous;
        assert oldBest <= x;
      }
    }
  }
  forall x | x in bad
    ensures position <= x
  { assert x in bad-remaining; }
}

method ValidateBatch(left: seq<int>, right: seq<int>, limit: int) returns (valid: bool, position: int)
  requires 0 <= limit
  ensures valid <==> (forall i :: 0 <= i < |left+right| ==> 0 <= (left+right)[i] <= limit)
  ensures valid ==> position == -1
  ensures !valid ==> 0 <= position < |left+right| && ((left+right)[position] < 0 || (left+right)[position] > limit)
{
  var values := left+right;
  var bad := InvalidPositions(values,limit);
  valid := bad == {};
  if valid {
    forall i | 0 <= i < |values|
      ensures 0 <= values[i] <= limit
    { if values[i] < 0 || values[i] > limit { assert i in bad; } }
    position := -1;
  }
  else { position := PickDiagnostic(bad); }
}
