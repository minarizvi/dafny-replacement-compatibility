method FindPos(xs: seq<int>, v: int) returns (i: int)
{
  i := 0;
  while i < |xs| && xs[i] < v
  {
    i := i + 1;
  }
}

method Place(xs: seq<int>, i: int, v: int) returns (ys: seq<int>)
{
  ys := xs[..i] + [v] + xs[i..];
}

method Insert(xs: seq<int>, v: int) returns (ys: seq<int>)
{
  var i := FindPos(xs, v);
  ys := Place(xs, i, v);
}
