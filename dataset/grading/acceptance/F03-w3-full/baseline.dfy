method toMultiset(s: string) returns (mset: multiset<char>)

{
    mset := multiset{};
    for i := 0 to |s|
    {

        mset := mset + multiset{s[i]};
    }

    return mset;
}

method msetEqual(s: multiset<char>, t: multiset<char>) returns (equal: bool)

{

    var scopy := s;
    while scopy != multiset{}
    {
        var x :| x in scopy;
        if !(x in t && s[x] == t[x]) {
           return false;
        }
        var removed := multiset{};

        scopy := scopy - removed[x := s[x]];
    }

    var tcopy := t;
    while tcopy != multiset{}
    {
        var x :| x in tcopy;
        if !(x in t && s[x] == t[x]) {
           return false;
        }
        var removed := multiset{};

        tcopy := tcopy - removed[x := s[x]];
    }

    return true;
}

method isAnagram(s: string, t: string) returns (equal: bool)

{
    var smset := toMultiset(s);
    var tmset := toMultiset(t);
    equal := msetEqual(smset, tmset);
}
