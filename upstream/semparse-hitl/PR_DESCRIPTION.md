# emit: a within-shape over an instance with no symbol raises EmitError, not KeyError

Applies to: leungmanhin/semantic-parsing-hitl 24e37182e64a20981d423ed1d851da6de5e3b3e8 (`git am 0001-*.patch`).

## Problem
`_Emitter.content_symbol` walks from a within-shape's referent down through scope operators and ends with a bare
`self.sym[iid]`. When the referent mints no symbol and is no scope over content that does (for example an
`identity` instance named in a frequency's `occasion`), this raises `KeyError`. `blocks.block_records` catches only
`EmitError`, so one such sentence stops the whole block (and any caller that lowers many notes in one run).

## Fix (2 lines, templates/tmpl/emit.py)
Before the final lookup, if the id has no symbol, raise `EmitError([...])` with a short finding, the same way
`fill` already does for a flat reference that mints no symbol. `block_records` then records the sentence as
`malformed` with that finding and carries on, as for every other emit problem.

## Test
`templates/tests/test_emit.py::EmitTests::test_a_within_shape_over_an_instance_with_no_symbol_is_an_emit_error`
(synthetic instances only). It fails on 24e37182 (KeyError) and passes with the patch.
`pytest tests/test_emit.py tests/test_blocks.py`: 63 passed with the patch applied to a clean 24e37182 checkout.

## Not changed
No catalog, prompt or shape changes; well-formed input emits exactly what it did before (the new branch is reached
only where the old code raised KeyError).
