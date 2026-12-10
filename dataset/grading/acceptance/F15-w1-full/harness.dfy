method IB_CheckIntent(resident: set<int>, pinned: set<int>, capacity: nat) returns (kept: set<int>)
  requires pinned <= resident
  requires |pinned| <= capacity
  ensures pinned <= kept <= resident
  ensures |kept| == (if |resident| <= capacity then |resident| else capacity)
{ kept := TrimCache(resident,pinned,capacity); }
