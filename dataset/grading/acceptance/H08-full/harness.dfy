method IB_CheckIntent(xs: seq<int>, k: int) returns (found: bool, at: int)
  ensures found == (k in xs)
  ensures found ==> 0 <= at < |xs| && xs[at] == k
{ found, at := Locate(xs, k); }
