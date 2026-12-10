ghost predicate IB_Sorted(xs: seq<int>) { forall i,j :: 0 <= i < j < |xs| ==> xs[i] <= xs[j] }
method IB_CheckIntent(xs: seq<int>, low: int, high: int) returns (start: int, stop: int)
  requires IB_Sorted(xs) && low <= high
  ensures 0 <= start <= stop <= |xs|
  ensures forall i :: 0 <= i < |xs| ==>
    (start <= i < stop <==> low <= xs[i] < high)
  ensures forall i :: 0 <= i < start ==> xs[i] < low
  ensures forall i :: stop <= i < |xs| ==> high <= xs[i]
{ start,stop := SortedWindow(xs,low,high); }
