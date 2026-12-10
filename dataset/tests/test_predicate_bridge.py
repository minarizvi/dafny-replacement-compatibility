import unittest
from intentbench.acceptance import predicate_bridge, tokens


class PredicateBridgeTests(unittest.TestCase):
    def test_target_and_extra_obligation_preserved(self):
        candidate = 'ghost predicate P(x:int) { x > 0 }'
        harness = 'ghost predicate IB_Pos(x:int) { x > 0 } method IB_CheckIntent() ensures true {} lemma IB_Extra() ensures false {}'
        bridge, mapping = predicate_bridge(candidate, harness)
        self.assertEqual(mapping, {'P': 'IB_Pos'})
        self.assertIn(
            'ensures forall IB_arg0:int :: P(IB_arg0) == IB_Pos(IB_arg0)', bridge.decode()
        )
        tail = tokens(bridge.decode())[tokens(bridge.decode()).index('ghost') :]
        call = ['IB_AutoEquivalence', '(', ')', ';']
        pos = next(i for i in range(len(tail)) if tail[i : i + 4] == call)
        del tail[pos : pos + 4]
        self.assertEqual(tail, tokens(harness))

    def test_strings_and_comments_are_not_declarations(self):
        c = '// ghost predicate P(x:int) { x > 0 }\nmethod f() { print "ghost predicate P(x:int) { x > 0 }"; }'
        self.assertEqual(predicate_bridge(c, 'method IB_CheckIntent() {}'), (b'', {}))

    def test_partial_predicates_are_not_proposed(self):
        c = 'ghost predicate P(x:int) requires x > 0 { x > 0 }'
        h = 'ghost predicate IB_Pos(x:int) { x > 0 } method IB_CheckIntent() {}'
        self.assertEqual(predicate_bridge(c, h), (b'', {}))

    def test_no_matching_signature(self):
        c = 'ghost predicate P(x:bool) { x }'
        h = 'ghost predicate IB_Pos(x:int) { x > 0 } method IB_CheckIntent() {}'
        self.assertEqual(predicate_bridge(c, h), (b'', {}))

    def test_existential_witness_remains_inside_proof(self):
        c = 'ghost predicate P(x:int) { exists i :: i == x }'
        h = 'ghost predicate IB_Pos(x:int) { exists i :: i == x } method IB_CheckIntent() {}'
        b, _ = predicate_bridge(c, h)
        self.assertIn('var IB_w0 :| IB_w0 == IB_arg0;', b.decode())
        self.assertNotIn('assume', tokens(b.decode()))
