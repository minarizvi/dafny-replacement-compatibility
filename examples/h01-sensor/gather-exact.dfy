method Gather(a: seq<int>, b: seq<int>) returns (m: seq<int>)
  ensures m == a + b
{
  m := a + b;
}
