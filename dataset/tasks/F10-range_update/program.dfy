// reference_candidate.dfy

method SplitPoint(lo: int, hi: int) returns (mid: int)
{
  mid := lo + (hi - lo) / 2;
}

method AddSegment(a: array<int>, lo: int, hi: int, delta: int)

{
  var i: int := lo;
  while i < hi
  {
    a[i] := a[i] + delta;
    i := i + 1;
  }
}

method ApplyRange(a: array<int>, lo: int, hi: int, delta: int)

{
  var mid: int := SplitPoint(lo, hi);
  AddSegment(a, lo, mid, delta);
  AddSegment(a, mid, hi, delta);
}
