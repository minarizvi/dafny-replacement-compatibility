

method IB_CheckIntent(v000: string, v003: string) returns (v004: bool)
    ensures (multiset(v000) == multiset(v003)) != v004

{
  v004 := f002(v000, v003);
}
