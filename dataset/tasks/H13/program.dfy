method Start(xs: seq<int>) returns (i: int)
{
  i := 0;
}

method Better(xs: seq<int>, i: int, j: int) returns (k: int)
{
  if xs[j] > xs[i] {
    k := j;
  } else {
    k := i;
  }
}

method Leader(xs: seq<int>) returns (best: int)
{
  best := Start(xs);
  var j := 0;
  while j < |xs|
  {
    best := Better(xs, best, j);
    j := j + 1;
  }
}
