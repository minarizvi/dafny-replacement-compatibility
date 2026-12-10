method Gather(a: seq<int>, b: seq<int>) returns (m: seq<int>)
{
  m := a + b;
}

method Above(m: seq<int>, limit: int) returns (o: seq<int>)
{
  o := [];
  var i := 0;
  while i < |m|
  {
    if m[i] > limit {
      o := o + [m[i]];
    }
    i := i + 1;
  }
}

method HasAlert(a: seq<int>, b: seq<int>, limit: int) returns (alert: bool)
{
  var m := Gather(a, b);
  var o := Above(m, limit);
  alert := |o| > 0;
}
