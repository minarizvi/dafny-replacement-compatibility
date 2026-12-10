

method IB_CheckIntent(s: string, t: string) returns (equal: bool)
    ensures (multiset(s) == multiset(t)) == equal

{
  equal := isAnagram(s, t);
}
