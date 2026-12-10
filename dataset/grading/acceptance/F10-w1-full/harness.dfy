method IB_CheckIntent(a: array<int>, lo: int, hi: int, delta: int)
  requires 0 <= lo <= hi <= a.Length
  modifies a
  ensures forall i :: 0 <= i < a.Length ==>
    a[i] == old(a[i]) + (if lo <= i < hi then delta else 0)
{ ApplyRange(a,lo,hi,delta); }
