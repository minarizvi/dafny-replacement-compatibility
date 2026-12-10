ghost predicate Sorted(xs: seq<int>)
{
  forall i,j :: 0 <= i < j < |xs| ==> xs[i] <= xs[j]
}

method SelectProbe(lo: int, hi: int) returns (mid: int)
  requires 0 <= lo < hi
  ensures lo <= mid < hi
  ensures mid == lo+(hi-lo)/2
{
  mid := lo + (hi-lo)/2;
}

method LowerBound(xs: seq<int>, value: int) returns (idx: int)
  requires Sorted(xs)
  ensures 0 <= idx <= |xs|
  ensures forall i :: 0 <= i < idx ==> xs[i] < value
  ensures forall i :: idx <= i < |xs| ==> value <= xs[i]
{
  var lo := 0;
  var hi := |xs|;
  while lo < hi
    invariant 0 <= lo <= hi <= |xs|
    invariant forall i :: 0 <= i < lo ==> xs[i] < value
    invariant forall i :: hi <= i < |xs| ==> value <= xs[i]
    decreases hi-lo
  {
    var mid := SelectProbe(lo,hi);
    if xs[mid] < value {
      lo := mid+1;
    } else {
      hi := mid;
    }
  }
  idx := lo;
}

method SortedWindow(xs: seq<int>, low: int, high: int) returns (start: int, stop: int)
  requires Sorted(xs) && low <= high
  ensures 0 <= start <= stop <= |xs|
  ensures forall i :: 0 <= i < |xs| ==>
    (start <= i < stop <==> low <= xs[i] < high)
  ensures forall i :: 0 <= i < start ==> xs[i] < low
  ensures forall i :: stop <= i < |xs| ==> high <= xs[i]
{
  start := LowerBound(xs,low);
  stop := LowerBound(xs,high);
  if start > stop {
    assert xs[stop] < low;
    assert high <= xs[stop];
    assert false;
  }
}
