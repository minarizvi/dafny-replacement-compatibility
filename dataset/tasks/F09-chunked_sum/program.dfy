// reference_candidate.dfy


method NextEnd(pos: int, size: int) returns (stop: int)
{
  stop := if pos + 2 <= size then pos + 2 else size;
}

method SumChunk(xs: seq<int>, start: int, stop: int)
    returns (part: int)
{
  var i: int := start;
  part := 0;
  while i < stop
  {
    part := part + xs[i];
    i := i + 1;
  }
}

method SumBatches(xs: seq<int>) returns (total: int)
{
  var pos: int := 0;
  total := 0;
  while pos < |xs|
  {
    var stop: int := NextEnd(pos, |xs|);
    var part: int := SumChunk(xs, pos, stop);
    total := total + part;
    pos := stop;
  }
  
  
  
}
