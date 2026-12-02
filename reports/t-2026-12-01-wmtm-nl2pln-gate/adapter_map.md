# Adapter mapping: NL2PLN output heads -> pinned rule vocabulary (sph-660127d9)

Fixed before any model call. Its counterpart is vocab_card.md (a83d3f3).
Rule: the adapter only renames heads and reorders arguments. It never invents atoms. A head that isn't listed is kept verbatim and counted as off-vocabulary. It is never dropped silently.

| NL2PLN head (observed in plnrag runs) | Rule head | Argument handling |
|---|---|---|
| IsA x C, where x is an instance (sk_*, named) | Member x C | same order |
| IsA A B, where A is a class | SubsetOf A B | same order |
| Inheritance A B | as for IsA (instance -> Member, class -> SubsetOf) | same order |
| PartOf x y | PartOf x y | identity |
| AtLocation x p | LocatedIn x p | same order |
| HasA x y | PartOf y x | swap |
| Past (P ...) / Future (P ...) | Past / Future | identity; the inner atom is mapped recursively |
| Agent/Patient/Theme/Experiencer/Stimulus/Recipient/Goal/Source/Location/Holder/Bearer/Time/Measure/Because | same | identity |
| UsedFor, CapableOf, MadeOf, other | none | kept, counted off-vocabulary |

Instance and class test: a token is an instance if it starts with sk_ or a quoted name, or is bound by Name. Otherwise it is a class.
Nested one-place predicates: these are asserted. This differs from clerk-ab's adapter (finding 4) and is disclosed here in advance.
