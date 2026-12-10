"""Reference input/output relation used to screen counterexamples before Dafny checks them."""

from collections import Counter


class QueryError(ValueError):
    pass


def strings(x):
    return isinstance(x, str) and all(not 0xD800 <= ord(c) <= 0xDFFF for c in x)


def behavior(world, inputs, output):
    """Is `output` a permitted result for `inputs` under the given target relation?

    Only the anagram family (F03) accepts counterexamples in this release. Inputs beyond
    the size bound return 'unknown', never 'allowed'.
    """
    if not isinstance(inputs, dict):
        raise QueryError('input must be an object')
    family, relation = world['family'], world['relation']
    if family != 'anagram' or relation not in {'equal', 'not_equal'}:
        raise QueryError('unrecognised formal relation')
    if set(inputs) != {'left', 'right'} or not all(strings(inputs[k]) for k in inputs):
        raise QueryError('left and right must be Unicode-scalar strings')
    left, right = inputs['left'], inputs['right']
    if max(len(left), len(right)) > 256:
        return {'status': 'unknown', 'reason': 'resource_limit', 'bound': '256 characters'}
    if type(output) is not bool:
        raise QueryError('Boolean output required')
    same_counts = Counter(left) == Counter(right)
    allowed = output == same_counts if relation == 'equal' else output != same_counts
    return {'status': 'allowed' if allowed else 'forbidden'}
