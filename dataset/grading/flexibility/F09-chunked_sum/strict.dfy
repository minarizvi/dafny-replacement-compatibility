ghost function PrefixSum(xs: seq<int>, n: nat): int
  requires n <= |xs|
{
  if n == 0 then 0 else PrefixSum(xs,n-1) + xs[n-1]
}

method NextEnd(pos: int, size: int) returns (stop: int)
  requires 0 <= pos < size
  ensures pos < stop <= size
  ensures stop == (if pos+2 <= size then pos+2 else size)
{
  stop := if pos + 2 <= size then pos + 2 else size;
}

method SumChunk(xs: seq<int>, start: int, stop: int) returns (part: int)
  requires 0 <= start <= stop <= |xs|
  ensures part == PrefixSum(xs,stop) - PrefixSum(xs,start)
{
  var i := start;
  part := 0;
  while i < stop
    invariant start <= i <= stop
    invariant part == PrefixSum(xs,i) - PrefixSum(xs,start)
  {
    part := part + xs[i];
    i := i + 1;
  }
}

method SumBatches(xs: seq<int>) returns (total: int)
  ensures total == PrefixSum(xs,|xs|)
  ensures exists ps: seq<int> :: |ps| == |xs|+1 && ps[0] == 0 && ps[|xs|] == total && (forall i :: 0 <= i < |xs| ==> ps[i+1] == ps[i]+xs[i])
{
  var pos := 0;
  total := 0;
  while pos < |xs|
    invariant 0 <= pos <= |xs|
    invariant total == PrefixSum(xs,pos)
    decreases |xs| - pos
  {
    var stop := NextEnd(pos,|xs|);
    var part := SumChunk(xs,pos,stop);
    total := total + part;
    pos := stop;
  }
  ghost var ps := seq(|xs|+1, i requires 0 <= i <= |xs| => PrefixSum(xs,i));
  assert |ps| == |xs|+1 && ps[0] == 0 && ps[|xs|] == total;
  assert forall i :: 0 <= i < |xs| ==> ps[i+1] == ps[i]+xs[i];
}
