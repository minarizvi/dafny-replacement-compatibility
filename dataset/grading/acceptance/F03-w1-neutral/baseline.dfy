method f000(v000: string) returns (v001: multiset<char>)

{
    v001 := multiset{};
    for v002 := 0 to |v000|
    {

        v001 := v001 + multiset{v000[v002]};
    }

    return v001;
}

method f001(v000: multiset<char>, v003: multiset<char>) returns (v004: bool)

{

    var v005 := v000;
    while v005 != multiset{}
    {
        var v006 :| v006 in v005;
        if !(v006 in v003 && v000[v006] == v003[v006]) {
           return false;
        }
        var v007 := multiset{};

        v005 := v005 - v007[v006 := v000[v006]];
    }

    var v008 := v003;
    while v008 != multiset{}
    {
        var v006 :| v006 in v008;
        if !(v006 in v003 && v000[v006] == v003[v006]) {
           return false;
        }
        var v007 := multiset{};

        v008 := v008 - v007[v006 := v000[v006]];
    }

    return true;
}

method f002(v000: string, v003: string) returns (v004: bool)

{
    var v009 := f000(v000);
    var v010 := f000(v003);
    v004 := f001(v009, v010);
}
