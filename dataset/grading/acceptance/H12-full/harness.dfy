method IB_CheckIntent(stock: map<int, int>, a: seq<int>, b: seq<int>) returns (left: map<int, int>)
  ensures forall c :: (if c in left then left[c] else 0) == (if c in stock then stock[c] else 0) - multiset(a)[c] - multiset(b)[c]
{ left := Remaining(stock, a, b); }
