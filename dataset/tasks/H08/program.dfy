method Index(xs: seq<int>) returns (pos: map<int, int>)
{
  pos := map[];
  var i := 0;
  while i < |xs|
  {
    if xs[i] !in pos {
      pos := pos[xs[i] := i];
    }
    i := i + 1;
  }
}

method Lookup(pos: map<int, int>, k: int) returns (found: bool, at: int)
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
{
  var pos := Index(xs);
  found, at := Lookup(pos, k);
}
