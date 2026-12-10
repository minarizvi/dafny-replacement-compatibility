method ChooseVictim(resident: set<int>, pinned: set<int>) returns (victim: int)
  requires pinned < resident
  ensures victim in resident-pinned
  ensures forall x :: x in resident-pinned ==> victim <= x
{
  var candidates := resident-pinned;
  victim :| victim in candidates;
  var remaining := candidates;
  while remaining != {}
    invariant remaining <= candidates
    invariant victim in candidates
    invariant forall x :: x in candidates-remaining ==> victim <= x
    decreases |remaining|
  {
    var item :| item in remaining;
    ghost var previous := remaining;
    ghost var oldBest := victim;
    remaining := remaining-{item};
    if item < victim { victim := item; }
    forall x | x in candidates-remaining
      ensures victim <= x
    {
      if x != item {
        assert x in candidates-previous;
        assert oldBest <= x;
      }
    }
  }
  forall x | x in candidates
    ensures victim <= x
  { assert x in candidates-remaining; }
}

method RemoveVictim(resident: set<int>, victim: int) returns (updated: set<int>)
  requires victim in resident
  ensures updated == resident-{victim}
  ensures |updated|+1 == |resident|
{
  updated := resident-{victim};
}

method TrimCache(resident: set<int>, pinned: set<int>, capacity: nat) returns (kept: set<int>)
  requires pinned <= resident
  requires |pinned| <= capacity
  ensures pinned <= kept <= resident
  ensures |kept| == (if |resident| <= capacity then |resident| else capacity)
{
  kept := resident;
  while |kept| > capacity
    invariant pinned <= kept <= resident
    invariant |kept| >= (if |resident| <= capacity then |resident| else capacity)
    decreases |kept|
  {
    assert |pinned| < |kept|;
    assert pinned != kept;
    assert pinned < kept;
    var victim := ChooseVictim(kept,pinned);
    kept := RemoveVictim(kept,victim);
  }
}
