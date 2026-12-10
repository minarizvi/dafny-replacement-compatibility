method SplitPoint(lo: int, hi: int) returns (mid: int)
  requires lo <= hi
  ensures lo <= mid <= hi
  ensures mid == lo+(hi-lo)/2
{
  mid := lo + (hi-lo)/2;
}

method AddSegment(a: array<int>, lo: int, hi: int, delta: int)
  requires 0 <= lo <= hi <= a.Length
  modifies a
  ensures forall i :: 0 <= i < a.Length ==>
    a[i] == old(a[i]) + (if lo <= i < hi then delta else 0)
{
  var i := lo;
  while i < hi
    invariant lo <= i <= hi
    invariant forall j :: 0 <= j < a.Length ==>
      a[j] == old(a[j]) + (if lo <= j < i then delta else 0)
  {
    a[i] := a[i] + delta;
    i := i + 1;
  }
}

method ApplyRange(a: array<int>, lo: int, hi: int, delta: int)
  requires 0 <= lo <= hi <= a.Length
  modifies a
  ensures forall i :: 0 <= i < a.Length ==>
    a[i] == old(a[i]) + (if lo <= i < hi then delta else 0)
{
  var mid := SplitPoint(lo,hi);
  AddSegment(a,lo,mid,delta);
  AddSegment(a,mid,hi,delta);
}
