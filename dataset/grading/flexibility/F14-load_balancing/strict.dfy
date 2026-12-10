method MinimumLoad(loads: seq<int>) returns (value: int)
  requires 0 < |loads|
  ensures value in loads
  ensures forall i :: 0 <= i < |loads| ==> value <= loads[i]
{
  value := loads[0];
  for i := 1 to |loads|
    invariant value in loads[..i]
    invariant forall j :: 0 <= j < i ==> value <= loads[j]
  {
    if loads[i] < value { value := loads[i]; }
  }
}

method SelectLeast(loads: seq<int>) returns (chosen: int)
  requires 0 < |loads|
  ensures 0 <= chosen < |loads|
  ensures forall i :: 0 <= i < |loads| ==> loads[chosen] <= loads[i]
  ensures forall i :: 0 <= i < chosen ==> loads[chosen] < loads[i]
{
  var value := MinimumLoad(loads);
  chosen := 0;
  while loads[chosen] != value
    invariant 0 <= chosen < |loads|
    invariant value in loads
    invariant forall j :: 0 <= j < chosen ==> loads[j] != value
    decreases |loads|-chosen
  {
    assert exists j :: 0 <= j < |loads| && loads[j] == value;
    chosen := chosen+1;
  }
}

method IncrementLoad(loads: seq<int>, chosen: int) returns (updated: seq<int>)
  requires 0 <= chosen < |loads|
  ensures |updated| == |loads|
  ensures forall i :: 0 <= i < |loads| ==> updated[i] == loads[i]+(if i == chosen then 1 else 0)
{
  updated := loads[chosen := loads[chosen]+1];
}

method AssignTwo(loads: seq<int>) returns (updated: seq<int>, first: int, second: int)
  requires 0 < |loads|
  requires forall i :: 0 <= i < |loads| ==> 0 <= loads[i]
  ensures 0 <= first < |loads| && 0 <= second < |loads|
  ensures forall i :: 0 <= i < |loads| ==> loads[first] <= loads[i]
  ensures forall i :: 0 <= i < |loads| ==> loads[second]+(if second == first then 1 else 0) <= loads[i]+(if i == first then 1 else 0)
  ensures |updated| == |loads|
  ensures forall i :: 0 <= i < |loads| ==> updated[i] == loads[i]+(if i == first then 1 else 0)+(if i == second then 1 else 0)
{
  first := SelectLeast(loads);
  var intermediate := IncrementLoad(loads,first);
  second := SelectLeast(intermediate);
  updated := IncrementLoad(intermediate,second);
}
