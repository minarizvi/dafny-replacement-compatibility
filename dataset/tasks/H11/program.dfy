method GoesLow(x: int, t: int) returns (b: bool)
{
  b := x < t;
}

method Push(s: seq<int>, x: int) returns (s2: seq<int>)
{
  s2 := s + [x];
}

method Bucket(xs: seq<int>, t: int) returns (low: seq<int>, high: seq<int>)
{
  low, high := [], [];
  var i := 0;
  while i < |xs|
  {
    var b := GoesLow(xs[i], t);
    if b {
      low := Push(low, xs[i]);
    } else {
      high := Push(high, xs[i]);
    }
    i := i + 1;
  }
}
