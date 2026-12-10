// reference_candidate.dfy

method ChooseVictim(resident: set<int>, pinned: set<int>) returns (victim: int)
{
  var candidates: set<int> := resident - pinned;
  victim :| victim in candidates;
  var remaining: set<int> := candidates;
  while remaining != {}
  {
    var item: int :| item in remaining;
    
    
    remaining := remaining - {item};
    if item < victim {
      victim := item;
    }
    
  }
  
}

method RemoveVictim(resident: set<int>, victim: int) returns (updated: set<int>)
{
  updated := resident - {victim};
}

method TrimCache(resident: set<int>, pinned: set<int>, capacity: nat)
    returns (kept: set<int>)
{
  kept := resident;
  while |kept| > capacity
  {
    
    
    
    var victim: int := ChooseVictim(kept, pinned);
    kept := RemoveVictim(kept, victim);
  }
}
