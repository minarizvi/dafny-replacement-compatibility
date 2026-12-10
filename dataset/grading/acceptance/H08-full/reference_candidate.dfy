method Index(xs: seq<int>) returns (pos: map<int, int>)
  ensures forall x :: x in pos <==> x in xs
  ensures forall x :: x in pos ==> 0 <= pos[x] < |xs| && xs[pos[x]] == x
{
  pos := map[];
  var i := 0;
  while i < |xs|
    invariant 0 <= i <= |xs|
    invariant forall x :: x in pos <==> x in xs[..i]
    invariant forall x :: x in pos ==> 0 <= pos[x] < i && xs[pos[x]] == x

  {
    assert xs[..i+1] == xs[..i] + [xs[i]];
    if xs[i] !in pos {
      pos := pos[xs[i] := i];
    }
    i := i + 1;
  }
  assert xs[..|xs|] == xs;
}

method Lookup(pos: map<int, int>, k: int) returns (found: bool, at: int)
  ensures found == (k in pos)
  ensures found ==> at == pos[k]
{
  if k in pos {
    found := true;
    at := pos[k];
  } else {
    found := false;
    at := -1;
  }
}

method Locate(xs: seq<int>, k: int) returns (found: bool, at: int)
  ensures found == (k in xs)
  ensures found ==> 0 <= at < |xs| && xs[at] == k
{
  var pos := Index(xs);
  found, at := Lookup(pos, k);
}
