
method f000(v000: string) returns (v001: multiset<char>)
    ensures multiset(v000) == v001
{
    v001 := multiset{};
    for v002 := 0 to |v000| 
        invariant v001 == multiset(v000[0..v002])
    {
        assert v000 == v000[0..v002] + [v000[v002]] + v000[(v002+1)..];
        // assert multiset(v000) == multiset(v000[0..v002])+multiset{v000[v002]}+multiset(v000[(v002+1)..]);
        v001 := v001 + multiset{v000[v002]};
    }
    assert v000 == v000[0..|v000|];
    // assert v001 == multiset(v000[0..|v000|]);
    return v001;
}

method f001(v000: multiset<char>, v003: multiset<char>) returns (v004: bool)
    ensures v000 == v003 <==> v004
{
    ghost var sremoved: multiset<char> := multiset{};
    var v005 := v000;
    while v005 != multiset{} 
        invariant v000 - sremoved == v005
        invariant sremoved !! v005
        invariant sremoved <= v000
        invariant forall v006 :: v006 in sremoved ==> v006 in v000 && v006 in v003 && v003[v006] == v000[v006]
    {
        var v006 :| v006 in v005;
        if !(v006 in v003 && v000[v006] == v003[v006]) {
           return false; 
        }
        var v007 := multiset{};
        // assert v007[v006 := v000[v006]] <= v000;
        sremoved := sremoved + v007[v006 := v000[v006]];
        v005 := v005 - v007[v006 := v000[v006]];
    }
    // assert v005 == multiset{};
    // assert v000 - sremoved == v005;
    // assert sremoved == v000;
    // assert forall v006 :: v006 in sremoved ==> v006 in v000 && v006 in v003 && v003[v006] == v000[v006];

    ghost var tremoved: multiset<char> := multiset{};
    var v008 := v003;
    while v008 != multiset{} 
        invariant v003 - tremoved == v008
        invariant tremoved !! v008
        invariant tremoved <= v003
        invariant forall v006 :: v006 in tremoved ==> v006 in v000 && v006 in v003 && v003[v006] == v000[v006]
    {
        var v006 :| v006 in v008;
        if !(v006 in v003 && v000[v006] == v003[v006]) {
           return false; 
        }
        var v007 := multiset{};
        tremoved := tremoved + v007[v006 := v000[v006]];
        v008 := v008 - v007[v006 := v000[v006]];
    }
    // assert forall v006 :: v006 in tremoved ==> v006 in v000 && v006 in v003 && v003[v006] == v000[v006];

    return true;
}

method f002(v000: string, v003: string) returns (v004: bool)
    ensures (multiset(v000) == multiset(v003)) == v004
{
    var v009 := f000(v000);
    var v010 := f000(v003);
    v004 := f001(v009, v010);
}
