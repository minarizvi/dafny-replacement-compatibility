method IB_CheckIntent(items: seq<int>, k: int) returns (n: int)
  ensures n == multiset(items)[k]
{ n := CountOf(items, k); }
