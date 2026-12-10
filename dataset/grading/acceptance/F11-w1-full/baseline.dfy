// reference_candidate.dfy


method SelectProbe(lo: int, hi: int) returns (mid: int)
{
  mid := lo + (hi - lo) / 2;
}

method LowerBound(xs: seq<int>, value: int) returns (idx: int)
{
  var lo: int := 0;
  var hi: int := |xs|;
  while lo < hi
  {
    var mid: int := SelectProbe(lo, hi);
    if xs[mid] < value {
      lo := mid + 1;
    } else {
      hi := mid;
    }
  }
  idx := lo;
}

method SortedWindow(xs: seq<int>, low: int, high: int)
    returns (start: int, stop: int)
{
  start := LowerBound(xs, low);
  stop := LowerBound(xs, high);
  
}
