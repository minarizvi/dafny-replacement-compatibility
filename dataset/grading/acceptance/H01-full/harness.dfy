method IB_CheckIntent(a: seq<int>, b: seq<int>, limit: int) returns (alert: bool)
  ensures alert == (exists x :: (x in a || x in b) && x > limit)
{ alert := HasAlert(a, b, limit); }
