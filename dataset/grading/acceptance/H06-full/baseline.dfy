method Split3(xs: seq<int>, p: int) returns (lo: seq<int>, eq: seq<int>, hi: seq<int>)
{
  if |xs| == 0 {
    lo, eq, hi := [], [], [];
  } else {
    var l, e, h := Split3(xs[1..], p);
    if xs[0] < p {
      lo, eq, hi := [xs[0]] + l, e, h;
    } else if xs[0] == p {
      lo, eq, hi := l, [xs[0]] + e, h;
    } else {
      lo, eq, hi := l, e, [xs[0]] + h;
    }
  }
}

method Join(x: seq<int>, y: seq<int>) returns (z: seq<int>)
{
  z := x + y;
}

method Separate(xs: seq<int>, ys: seq<int>, p: int) returns (small: seq<int>, large: seq<int>)
{
  var lo1, eq1, hi1 := Split3(xs, p);
  var lo2, eq2, hi2 := Split3(ys, p);
  var a := Join(lo1, eq1);
  var b := Join(lo2, eq2);
  small := Join(a, b);
  large := Join(hi1, hi2);
}
