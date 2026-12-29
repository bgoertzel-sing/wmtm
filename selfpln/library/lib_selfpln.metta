; lib_selfpln.metta
; Self-epistemic PLN: inference about what a self-modifying system is like, across its versions, copies and modes.
; Theory and derivations: "Self-Epistemic PLN via Probabilistic Distinction Calculus".
; Version 1.1, 17 December 2026.  Corrects the rule retest, which now also needs the old version's results on the cases
; that changed, and the function FromLaw near 0 and 1.  Of several results SelfPLN.Ask now takes the narrowest, not the
; most confident.  Its effort no longer doubles with every version in a chain, and chains may be 40 rules deep, not 12.
; Version 1.2, 29 December 2026, adds the option declarations-by-kind (Truth_Declared), off unless it is turned on.
; Load after lib_pln (trueagi-io/PLN).  Same conventions: truth values (stv strength confidence), horizon 1,
; evidence weight w = c/(1-c), and (Sentence (statement truth) evidence) atoms.
;
;   Part 1  the rules, as atoms: what each one matches and what it adds
;   Part 2  their truth functions
;   Part 3  chaining over an Atomspace, with these rules and PLN's own: forward (SelfPLN.Derive) and from a question
;           (SelfPLN.Ask)
;   Part 4  the same rules inside PLN's own reasoner (PLN.Derive, PLN.Query)
;
; To try it, put some beliefs into a space and ask:
;   !(SelfPLN.Tell &kb ((Sentence ((Implication (Being v7) careful) (Counted 19 20)) (tests7))
;                       (Sentence ((Implication (Being v8) (As v7 careful)) (Counted 190 200)) (probes78))))
;   !(SelfPLN.Print (SelfPLN.Ask &kb (Implication (Being v8) careful)))

;; ====================================================================== PART 1. THE RULES
; Everything is an ordinary PLN statement about the running system.  What is believed of version $v is
;   (Implication (Being $v) $S)     when the running system is $v, $S holds
; and $S can be any PLN statement, or one of
;   (As $v $S)     on a case of $S it does what $v would do
;   (Uses $m)      it calls its part $m               (Sees $x)       it sees $x
;   (Reports $S)   it reports that $S                 (Believes $S)   it acts as if $S
;   (Passes $k)    it passes a case of contract $k    (Knows $k)      it knows that it meets $k, by the margin given
; Also used: (On $S), the case at hand is one of $S; (Differ $v $w $m), $v and $w differ only in their part $m; and,
; without truth values, (Contract $k $theta) and (Member $v $family).
; If the system remembers, $v stands for a version together with its memory.  Two versions that have been running since
; they parted then no longer differ only in the part that was changed.
;
; A rule is (Rule name (, premise ...) conclusion).  Premises:
;   (statement truth)              matches a Sentence; in a chain it may itself have been inferred
;   (Given (statement truth))      the same, but a chain starts from what it finds in the Atomspace
;   (Law (statement truth))        looked up, and has to be general knowledge
;   (Base (statement truth))       a base rate, looked up if it can be
;   (Where condition)              has to hold
;   (All $x (, premise ...) $xs)   $xs collects the value of $x in every match of the inner premises
;   anything else                  matches an atom as it stands
; Premises have to rest on separate evidence, apart from base rates, and the conclusion rests on all of it.
; Context: every rule also works under a condition $F, that is, with (Implication $F statement) for each statement.
; General knowledge, such as (Implication rain wet), may be used under any condition as it is.

; --- inside one self-state
(Rule cases                                            ; reason by cases on whether $M holds
   (, (Given ((Implication $M $C) $T1))
      (Given ((Implication (Not $M) $C) $T2))
      ($M $Q))
   ($C (Truth_Cases $Q $T1 $T2)))

(Rule one-case                                         ; modus ponens, with the other case left open
   (, (Given ((Implication $M $C) $T1))
      ($M $Q))
   ($C (Truth_Cases $Q $T1 (stv 0.5 0.0))))

(Rule report                                           ; what follows when it reports that $M
   (, (Given ((Implication (Reports $M) $M) $H))       ; how often such reports are right
      ((Implication $M $C) $T1)
      (Base ($M $P))                                   ; how often $M holds anyway
      (Base ($C $T0)))                                 ; how often $C holds anyway
   ((Implication (Reports $M) $C) (Truth_Report $H $P $T1 $T0)))

(Rule self-fulfilling                                  ; the strength at which belief in $S and its truth agree
   (, (Given ((Implication (Believes $S) $S) $Tr))
      (Given ((Implication (Not (Believes $S)) $S) $Tq)))
   ($S (Truth_SelfFulfilling $Tr $Tq)))

(Rule pool                                             ; revision
   (, (Sentence ($S $T1) $E1)
      (Sentence ($S $T2) $E2)
      (Where (StampDisjoint $E1 $E2)))
   (Sentence ($S (Truth_Revision $T1 $T2)) (StampUnion $E1 $E2)))

(Rule overlap                                          ; revision when part of the evidence is shared
   (, (Sentence ($S $T1) $E1)
      (Sentence ($S $T2) $E2)
      (Sentence ($S $T0) $E0)                          ; what is believed on the shared part alone
      (Where (StampCommon $E1 $E2 $E0)))
   (Sentence ($S (Truth_Overlap $T1 $T2 $T0)) (StampUnion $E1 $E2)))

; --- from one self-state to another
(Rule cross
   (, ((Implication (Being $w) (As $v $S)) $Tau)
      ((Implication (Being $v) $S) $T))
   ((Implication (Being $w) $S) (Truth_Cross $Tau $T)))

(Rule retest                                           ; with results of both on the cases where they differ
   (, (Given ((Implication (Being $w) (Implication (Not (As $v $S)) $S)) $Tnew))
      (Given ((Implication (Being $v) (Implication (Not (As $w $S)) $S)) $Told))
      ((Implication (Being $w) (As $v $S)) $Tau)
      ((Implication (Being $v) $S) $T))
   ((Implication (Being $w) $S) (Truth_Retest $Tau $T $Tnew $Told)))

; --- how far two self-states agree
(Rule compose
   (, ((Implication (Being $w) (As $v $S)) $Tau2)
      ((Implication (Being $v) (As $u $S)) $Tau1))
   ((Implication (Being $w) (As $u $S)) (Truth_Compose $Tau1 $Tau2)))

(Rule parts                                            ; only cases that use the part they differ in can differ
   (, ((Differ $v $w $m) $D)
      ((Implication (On $S) (Uses $m)) $U))
   ((Implication (Being $w) (As $v $S)) (Truth_Parts $D $U)))

(Rule same-part                                        ; two changes to one part are one change to it
   (, ((Differ $u $v $m) $D1)
      ((Differ $v $w $m) $D2))
   ((Differ $u $w $m) (Truth_Compose $D1 $D2)))

(Rule downstream                                       ; $C depends on the version only through $S
   (, (Law ((Implication $S $C) $T1))
      ((Implication (Being $w) (As $v $S)) $Tau))
   ((Implication (Being $w) (As $v $C)) (Truth_Downstream $Tau $T1)))

(Rule mirror
   (, ((Implication (Being $w) (As $v $S)) $Tau))
   ((Implication (Being $v) (As $w $S)) $Tau))

; --- knowing that a contract is met
(Rule verified
   (, (Contract $k $theta)
      (Given ((Implication (Being $v) (Passes $k)) (stv $s $c)))
      (Where (>= $s $theta))
      (Where (>= $c 1.0)))                             ; all the cases of $k were run
   ((Implication (Being $v) (Knows $k)) (Truth_Margin (stv $s $c) $theta)))

(Rule still-knows
   (, (Contract $k $theta)
      ((Implication (Being $w) (As $v (Passes $k))) (stv $tau $d))
      ((Implication (Being $v) (Knows $k)) (stv $m $c))
      (Where (Left $m $tau)))                          ; some margin is left
   ((Implication (Being $w) (Knows $k)) (Truth_MarginAfter (stv $m $c) (stv $tau $d))))

(Rule knows-infers
   (, ((Implication (Being $v) (Knows (Implication $k $l))) $N)
      ((Implication (Being $v) (Knows $k)) $M))
   ((Implication (Being $v) (Knows $l)) (Truth_MarginBoth $M $N)))

(Rule known-so-true
   (, (Contract $k $theta)
      ((Implication (Being $v) (Knows $k)) (stv $m $c)))
   ((Implication (Being $v) $k) (Truth_Known (stv $m $c))))

; --- which copy am I
(Rule which-copy                                       ; equal prior weights
   (, (Member $v $family)
      ((Implication (Being $v) (Sees $x)) $T)
      (All $p (, (Member $j $family)
                 ((Implication (Being $j) (Sees $x)) (stv $p $c))) $ps))
   ((Implication (Sees $x) (Being $v)) (Truth_WhichCopy $T $ps)))

;; ====================================================================== PART 2. TRUTH FUNCTIONS
; (stv s c) stands for a law over rates with mean m = c s + (1-c)/2 and standard deviation u sqrt(m(1-m)),
; where the spread u = 1/sqrt(w+2) = sqrt((1-c)/(2-c)).  No evidence: 1/sqrt(2).  Certainty: 0.
(= (Spread $c) (sqrt-math (/ (- 1.0 $c) (- 2.0 $c))))
(= (SpreadToConfidence $u)
   (let $v (* $u $u)
        (if (>= $v 0.5) 0.0 (/ (- 1.0 (* 2.0 $v)) (- 1.0 $v)))))
(= (Credence (stv $s $c)) (+ (* $c $s) (* 0.5 (- 1.0 $c))))
(= (Deviation (stv $s $c))
   (let $m (Credence (stv $s $c)) (* (Spread $c) (sqrt-math (* $m (- 1.0 $m))))))
(= (FromLaw $m $var)                                   ; the truth value with this mean and variance
   (let* (($m1 (clamp $m 0.0 1.0)) ($mm (* $m1 (- 1.0 $m1)))
          ($c (if (<= $var 0.0)
                  1.0
                  (if (<= $mm 0.0) 0.0 (SpreadToConfidence (sqrt-math (/ $var $mm)))))))
         (if (<= (- 1.0 $c) (* 2.0 (min $m1 (- 1.0 $m1))))
             (if (<= $c 0.0) (stv 0.5 0.0) (stv (/ (- $m1 (* 0.5 (- 1.0 $c))) $c) $c))
             (if (>= $var 0.125)
                 (stv 0.5 0.0)
                 (stv (if (< $m1 0.5) 0.0 1.0) (ConfidenceAtEnd $var 1.0 24))))))
; Sometimes no strength gives a mean that near to 0 or 1 at so large a variance.  Then the strength is 0 or 1, and the
; confidence the one at which the variance is right.  With y = 1-c, y^2 (2-y) = 4 var (1+y), solved here from above.
(= (ConfidenceAtEnd $var $y $n)
   (if (<= $n 0)
       (- 1.0 $y)
       (ConfidenceAtEnd $var (min 1.0 (sqrt-math (/ (* (* 4.0 $var) (+ 1.0 $y)) (- 2.0 $y)))) (- $n 1))))

; Cases.  R = Q R1 + (1-Q) R2.  The doubt about the two branches is added in the worst case, since they can share a
; weakness; the doubt about $M comes from separate evidence and counts by how much hangs on $M.
(= (Truth_Cases $Q $T1 $T2)
   (let* (($q (Credence $Q)) ($dq (Deviation $Q))
          ($m1 (Credence $T1)) ($d1 (Deviation $T1))
          ($m2 (Credence $T2)) ($d2 (Deviation $T2))
          ($within (+ (* $q $d1) (* (- 1.0 $q) $d2)))
          ($gap (+ (* (- $m1 $m2) (- $m1 $m2)) (* (- $d1 $d2) (- $d1 $d2)))))
         (FromLaw (+ (* $q $m1) (* (- 1.0 $q) $m2))
                  (+ (* $within $within) (* (* $dq $dq) $gap)))))

; Report skill r = (h-p)/(1-p), with h how often the report is right and p how often what it says holds anyway.  The
; mean is that of PLN's deduction, m0 + r (m1 - m0).  A report that is right less often than chance counts against.
(= (Truth_Report $H $P $T1 $T0)
   (let* (($h (Credence $H)) ($p (Credence $P)) ($m1 (Credence $T1)) ($m0 (Credence $T0))
          ($r (/ (- $h $p) (- 1.0 $p)))
          ($within (+ (* (abs-math $r) (Deviation $T1)) (* (- 1.0 $r) (Deviation $T0))))
          ($dh (/ (* (- $m1 $m0) (Deviation $H)) (- 1.0 $p)))
          ($dp (/ (* (* (- $m1 $m0) (- 1.0 $h)) (Deviation $P)) (* (- 1.0 $p) (- 1.0 $p)))))
         (FromLaw (+ $m0 (* $r (- $m1 $m0)))
                  (+ (* $within $within) (+ (* $dh $dh) (* $dp $dp))))))

; Crossing a link.  Nothing is known about the cases that changed, so the strength stays and the spread grows.
; Agreement that has not been verified counts as change.
(= (Agreement (stv $tau $d)) (* $tau $d))
(= (Truth_Cross $Tau (stv $s $c))
   (let $a (Agreement $Tau)
        (stv $s (SpreadToConfidence (+ (* $a (Spread $c)) (* (- 1.0 $a) (sqrt-math 0.5)))))))
(= (Truth_Compose (stv $s1 $c1) (stv $s2 $c2)) (stv (* $s1 $s2) (* $c1 $c2)))
(= (Truth_Parts (stv $e $d) (stv $u $c)) (stv (* $e (- 1.0 $u)) (* $d $c)))
(= (Truth_Downstream (stv $tau $d) (stv $s $c)) (stv $tau (* $d $c)))

; Retest.  With D the share of cases that changed, the rate moves by D times the difference between the two versions on
; those cases.  Their results there are for the same cases, so the two doubts are added in the worst case.
(= (Truth_Retest $Tau $T $Tnew $Told)
   (let* (($d (- 1.0 (Credence $Tau))) ($dd (Deviation $Tau)) ($dt (Deviation $T))
          ($gain (- (Credence $Tnew) (Credence $Told)))
          ($doubt (+ (Deviation $Tnew) (Deviation $Told)))
          ($d2 (* $doubt $doubt)))
         (FromLaw (+ (Credence $T) (* $d $gain))
                  (+ (* $dt $dt) (+ (* (* $d $d) $d2) (* (* $dd $dd) (+ (* $gain $gain) $d2)))))))

; The same on evidence weights, for charts with other horizons: convert to evidence weight (w = K c/(1-c)),
; apply LinkWeight, convert back.
(= (LinkWeight $w $a)
   (let $u (+ (/ $a (sqrt-math (+ $w 2.0))) (* (- 1.0 $a) (sqrt-math 0.5)))
        (- (/ 1.0 (* $u $u)) 2.0)))

; Inclusion-exclusion on evidence weights.
(= (Truth_Overlap (stv $sa $ca) (stv $sb $cb) (stv $s0 $c0))
   (let* (($wa (Truth_c2w $ca)) ($wb (Truth_c2w $cb)) ($w0 (Truth_c2w $c0))
          ($w (- (+ $wa $wb) $w0)))
         (stv (/safe (- (+ (* $wa $sa) (* $wb $sb)) (* $w0 $s0)) $w) (Truth_w2c $w))))

; The strength of (Knows $k) is a margin, not a frequency: how much of the outputs could change before the pass rate
; on the cases of $k fell below its threshold.
(= (Truth_Margin (stv $s $c) $theta) (stv (- $s $theta) $c))
(= (Left $m $tau) (> (+ $m $tau) 1.0))
(= (Truth_MarginAfter (stv $m $c) (stv $tau $d)) (stv (- (+ $m $tau) 1.0) (min $c $d)))
(= (Truth_Known (stv $m $c)) (stv 1.0 $c))
(= (Truth_MarginBoth (stv $m $c) (stv $n $d)) (stv (min $m $n) (min $c $d)))

; s = r s + q (1-s) has the solution q/(1+q-r).  As r-q -> 1 the belief certifies itself and confidence goes to 0.
; The two rates must come from trying both, not from passive observation.
(= (Truth_SelfFulfilling (stv $r $cr) (stv $q $cq))
   (let $D (- (+ 1.0 $q) $r)
        (if (< $D 0.0001)
            (stv 0.5 0.0)
            (let $s (/ $q $D)
                 (stv $s (SpreadToConfidence (/ (+ (* $s (Spread $cr)) (* (- 1.0 $s) (Spread $cq))) $D)))))))

; Bayes' rule with equal priors; $ps are the likelihoods of all members of the family.
(= (Truth_WhichCopy (stv $p $c) $ps) (stv (/safe $p (foldl-atom $ps 0.0 +)) $c))

; From counts to a truth value, and what to read off one.  Know and CannotRuleOut are the ends of a 90% interval.
(= (Counted $yes $n) (stv (/ (* 1.0 $yes) $n) (Truth_w2c (* 1.0 $n))))
(= (Know $T) (max 0.0 (- (Credence $T) (* 1.64 (Deviation $T)))))
(= (CannotRuleOut $T) (min 1.0 (+ (Credence $T) (* 1.64 (Deviation $T)))))

;; ---------------------------------------------------------------------- how often declarations are right (version 1.2)
; $record is what became of earlier declarations: for each kind, right and total in each history it was made in, as in
;   ((no-change ((3 3) (1 2))) (improves ((1 4))))
; (Truth_Declared $kind $record) is the truth of (Implication (Reports $S) $S) for a new declaration of kind $kind.
; As in version 1.1 all declarations are counted together, unless the option is turned on:
;   !(add-atom &self (SelfPLN.Option declarations-by-kind))
; Then a kind has its own rate, and borrows from the other kinds as far as kinds are alike.  The rule and its reasons:
; harness/results/wp4_kinds/RULE.md.  The record must not be empty.
(= (SelfPLN.HasOption $name) (not (== (collapse (match &self (SelfPLN.Option $name) $name)) ())))
(= (Truth_Declared $kind $record)
   (if (SelfPLN.HasOption declarations-by-kind) (Truth_ByKind $kind $record) (Truth_AllKinds $record)))

(= (SelfPLN.Sum $xs) (foldl-atom $xs 0 +))
(= (SelfPLN.Mean $xs) (/ (* 1.0 (SelfPLN.Sum $xs)) (length $xs)))
(= (SelfPLN.Histories $entry) (second-from-pair $entry))
(= (SelfPLN.Rate $pair) (/ (* 1.0 (first-from-pair $pair)) (second-from-pair $pair)))
(= (Truth_AllKinds $record)
   (let $all (foldl-atom (map-atom $record SelfPLN.Histories) () append)
        (Counted (SelfPLN.Sum (map-atom $all first-from-pair)) (SelfPLN.Sum (map-atom $all second-from-pair)))))

; How much rates differ beyond chance: their variance, less what chance explains at these sizes and the overall rate $p.
(= (SelfPLN.Between $rates $sizes $p)
   (let* (($m (SelfPLN.Mean $rates))
          ($var (/ (SelfPLN.Sum (map-atom $rates $r (* (- $r $m) (- $r $m)))) (- (length $rates) 1.0)))
          ($chance (SelfPLN.Mean (map-atom $sizes $n (/ (* $p (- 1.0 $p)) $n)))))
         (max 0.0 (- $var $chance))))

; One kind: (right total) in independent declarations.  From a single history it is worth one.
(= (SelfPLN.KindCount $entry)
   (let* (($h (SelfPLN.Histories $entry))
          ($n (* 1.0 (SelfPLN.Sum (map-atom $h second-from-pair))))
          ($p (/ (SelfPLN.Sum (map-atom $h first-from-pair)) $n)) ($pq (* $p (- 1.0 $p))))
         (if (== (length $h) 1)
             ($p 1.0)
             (if (<= $pq 0.0)
                 ((* $p $n) $n)
                 (let* (($between (SelfPLN.Between (map-atom $h SelfPLN.Rate) (map-atom $h second-from-pair) $p))
                        ($w (/ $pq (+ (/ $pq $n) (/ $between (length $h))))))
                       ((* $p $w) $w))))))

(= (Truth_ByKind $kind $record)
   (if (< (length $record) 2)
       (Truth_AllKinds $record)
       (let* (($own (filter-atom $record $e (== (first-from-pair $e) $kind)))
              ($others (map-atom (filter-atom $record $e (not (== (first-from-pair $e) $kind))) SelfPLN.KindCount))
              ($mine (map-atom $own SelfPLN.KindCount)) ($all (append $mine $others))
              ($sizes (map-atom $all second-from-pair))
              ($q (/ (SelfPLN.Sum (map-atom $all first-from-pair)) (SelfPLN.Sum $sizes))) ($pq (* $q (- 1.0 $q)))
              ($n (SelfPLN.Sum (map-atom $others second-from-pair)))
              ($p0 (/ (SelfPLN.Sum (map-atom $others first-from-pair)) $n))
              ($between (SelfPLN.Between (map-atom $all SelfPLN.Rate) $sizes $q))
              ($n0 (if (<= $pq 0.0) $n (/ $pq (+ (/ $pq $n) (+ (/ $between (length $others)) $between))))))
             (Counted (+ (SelfPLN.Sum (map-atom $mine first-from-pair)) (* $p0 $n0))
                      (+ (SelfPLN.Sum (map-atom $mine second-from-pair)) $n0)))))

;; ====================================================================== PART 3. CHAINING OVER AN ATOMSPACE
; Evidence is a sorted list of identifiers.
(= (StampUnion $E1 $E2) (unique-atom (msort (append $E1 $E2))))
(= (StampCommon $E1 $E2 $E) (== (intersection-atom $E1 $E2) $E))

; General knowledge: an implication that is not about one self-state or one kind of case
(= (General $S)
   (case $S
      (((Implication (Being $v) $X) False)
       ((Implication (On $k) $X) False)
       ((Implication $A $B) True)
       ($other False))))

; Whether $S, found without a condition, may be used under $F.  General knowledge may; what holds of one self-state
; may not be used for another.
(= (Applies $F $S)
   (case ($F $S)
      ((((Being $w) (Implication (Being $v) $X)) False)
       (((On $j) (Implication (On $k) $X)) False)
       (($G (Implication $A $B)) True)
       (($G (Inheritance $A $B)) True)
       (($G (Similarity $A $B)) True)
       (($G (Equivalence $A $B)) True)
       ($other False))))

(= (SelfPLN.Kind $x)
   (let $head (car-atom $x)
        (if (== $head Where) condition
        (if (== $head All) collection
        (if (== $head Base) base
        (if (== $head Given) given
        (if (== $head Law) law
        (if (== $head Sentence) sentence
        (if (== (size-atom $x) 2) statement structure)))))))))

; Where statement $S is found, without a condition or under condition $F: (truth evidence).  To differ goes both ways.
(= (SelfPLN.Find $space () $S) (match $space (Sentence ($S $T) $E) ($T $E)))
(= (SelfPLN.Find $space () (Differ $v $w $m)) (match $space (Sentence ((Differ $w $v $m) $T) $E) ($T $E)))
(= (SelfPLN.Find $space ($F) $S) (match $space (Sentence ((Implication $F $S) $T) $E) ($T $E)))
(= (SelfPLN.Find $space ($F) $S) (match $space (Sentence ($S $T) $E) (if (Applies $F $S) ($T $E) (empty))))

; The value of a truth function, some of whose arguments may be probabilities of terms, (STV term).  None if one of
; them is not known.
(= (SelfPLN.Value $truth) (let $inputs (map-atom $truth SelfPLN.Input) (reduce $inputs)))
(= (SelfPLN.Input $x) (if (SelfPLN.IsTerm $x) (let $term (second-from-pair $x) (STV $term)) $x))
(= (SelfPLN.IsTerm $x) (and (is-expr $x) (== (car-atom $x) STV)))

; --- one step: every way to apply a rule, without a condition and under each one, with the atom it adds
(= (SelfPLN.Fire $space $name)
   (let* (($found (unique-atom (collapse (match $space (Sentence ((Implication $F $X) $T) $E) ($F)))))
          ($contexts (cons-atom () $found))
          ($atoms (unique-atom (collapse (let $context (superpose $contexts)
                     (match &self (Rule $name $premises $conclusion)
                        (SelfPLN.Match $space $context (cdr-atom $premises) $conclusion ())))))))
         (superpose $atoms)))

(= (SelfPLN.Match $space $context $premises $conclusion $E)
   (if (== $premises ())
       (SelfPLN.Conclude $context $conclusion $E)
       (let* (($p (car-atom $premises)) ($rest (cdr-atom $premises)))
             (case (SelfPLN.Kind $p)
                ((statement  (let* ((($S $T) $p)
                                    (($T $E1) (SelfPLN.Find $space $context $S)))
                                   (if (StampDisjoint $E $E1)
                                       (SelfPLN.Match $space $context $rest $conclusion (StampUnion $E $E1))
                                       (empty))))
                 (given      (let (Given $q) $p
                                (SelfPLN.Match $space $context (cons-atom $q $rest) $conclusion $E)))
                 (law        (let* (((Law ($S $T)) $p)
                                    (($T $E1) (SelfPLN.Find $space () $S)))
                                   (if (and (General $S) (StampDisjoint $E $E1))
                                       (SelfPLN.Match $space $context $rest $conclusion (StampUnion $E $E1))
                                       (empty))))
                 (base       (let* (((Base ($S $T)) $p)
                                    (($T $E1) (SelfPLN.Find $space $context $S)))
                                   (SelfPLN.Match $space $context $rest $conclusion (StampUnion $E $E1))))
                 (condition  (let (Where $condition) $p
                                (if (reduce $condition)
                                    (SelfPLN.Match $space $context $rest $conclusion $E)
                                    (empty))))
                 (collection (let* (((All $x $inner $xs) $p)
                                    (($xs $E1) (SelfPLN.Collect $space $context $x $inner)))
                                   (SelfPLN.Match $space $context $rest $conclusion (StampUnion $E $E1))))
                 ($other     (match $space $p (SelfPLN.Match $space $context $rest $conclusion $E))))))))

(= (SelfPLN.Collect $space $context $x $inner)
   (let $found (collapse (SelfPLN.Match $space $context (cdr-atom $inner) (All $x) ()))
        ((map-atom $found first-from-pair) (foldl-atom (map-atom $found second-from-pair) () StampUnion))))

(= (SelfPLN.Conclude $context $conclusion $E)
   (case (SelfPLN.Kind $conclusion)
      ((statement  (let* ((($S $truth) $conclusion) ($T (SelfPLN.Value $truth)))
                         (if (== $context ())
                             (Sentence ($S $T) $E)
                             (let ($F) $context (Sentence ((Implication $F $S) $T) $E)))))
       (sentence   (let* (((Sentence ($S $truth) $stamp) $conclusion) ($T (reduce $truth)) ($E1 (reduce $stamp)))
                         (if (== $context ()) (Sentence ($S $T) $E1) (empty))))
       (collection (let (All $x) $conclusion ($x $E)))
       ($other     $conclusion))))

; --- forward: apply the named rules until nothing new comes out, at most $rounds times; returns how many atoms were
; added.  One belief is kept per statement and body of evidence.
(= (SelfPLN.Derive $space $names $rounds)
   (if (<= $rounds 0)
       0
       (let* (($found (collapse (let $name (superpose $names) (SelfPLN.Fire $space $name))))
              ($added (collapse (let $atom (superpose $found) (SelfPLN.Add $space $atom)))))
             (if (== $added ()) 0 (+ (length $added) (SelfPLN.Derive $space $names (- $rounds 1)))))))
(= (SelfPLN.Add $space $atom)
   (if (== (SelfPLN.Same $space $atom) ()) (add-atom $space $atom) (empty)))
(= (SelfPLN.Same $space $atom)
   (case $atom
      (((Sentence ($S $T) $E) (collapse (match $space (Sentence ($S $T1) $E) found)))
       ($other (collapse (match $space $atom found))))))

; --- from a question: what can be concluded about $goal, in a chain at most $n rules deep (40 if not stated), without
; the evidence listed in $used (none if not stated)?  Returns (truth evidence proof), or () if nothing can.
; The proof with the narrowest result is pooled with whatever else can be shown from other evidence.  No item of evidence
; is used twice in a proof, so there are no circles.  A $goal with variables gets an answer for every way to fill them in.
(= (SelfPLN.Ask $space $goal) (SelfPLN.Ask $space $goal 40 ()))
(= (SelfPLN.Ask $space $goal $n) (SelfPLN.Ask $space $goal $n ()))
(= (SelfPLN.Ask $space $goal $n $used)
   (if (is-ground $goal)
       (SelfPLN.Try $space $goal $n $used ())
       (let* (($start (SelfPLN.Start))
              ($found (unique-atom (collapse (let $p (SelfPLN.Prove $space $goal $n 3 $used) $goal))))
              ($instance (superpose $found)))
             (if (is-ground $instance) (SelfPLN.Try $space $instance $n $used ()) (empty)))))

; How many questions may come up on the way to an answer.  If there are more, the search is cut short, and what it has
; found is compared with what can be found in chains half as deep.
(= (SelfPLN.Effort) 2000)
(= (SelfPLN.Try $space $goal $n $used $best)
   (let* (($start (SelfPLN.Start))
          ($r (SelfPLN.Solve $space $goal $n $used))
          ($best1 (if (== $r ()) $best (if (SelfPLN.Better $goal $r $best) $r $best))))
         (if (or (<= $n 1) (< (SelfPLN.Count) (SelfPLN.Effort)))
             $best1
             (SelfPLN.Try $space $goal (floor-math (/ $n 2)) $used $best1))))
(= (SelfPLN.Start)
   (let* (($new (translatePredicate (trie_new $answers)))
          ($set (translatePredicate (nb_setval SelfPLN.Answers $answers)))
          ($none (SelfPLN.SetBarred ())))
         (translatePredicate (nb_setval SelfPLN.Count 0))))
(= (SelfPLN.Count) (let $get (translatePredicate (nb_getval SelfPLN.Count $k)) $k))

; The same question may come up many times on the way, each time with other evidence used up.  An answer found before is
; still the one to give if it rests on nothing that is used now, and if all evidence that was out of bounds then is so now
; as well.  Without this, the effort would double with every version in a chain.
(= (SelfPLN.Solve $space $goal $n $used)
   (let* (($get (translatePredicate (nb_getval SelfPLN.Answers $answers)))
          ($key ($goal (filter-atom $used SelfPLN.IsMark)))
          ($known (collapse (let* (($hit (translatePredicate (trie_lookup $answers $key $kept)))
                                   (($m $r $barred) (superpose $kept)))
                                  (if (and (>= $m $n) (and (StampDisjoint (SelfPLN.Evidence $r) $used)
                                                           (== (subtraction-atom $barred $used) ())))
                                      ($r $barred)
                                      (empty))))))
         (if (== $known ())
             (let* (($k (+ 1 (SelfPLN.Count)))
                    ($set (translatePredicate (nb_setval SelfPLN.Count $k)))
                    ($before (SelfPLN.Barred))
                    ($none (SelfPLN.SetBarred ()))
                    ($r (case (SelfPLN.Enter $space $goal $used)
                           (((barred $v) ())
                            ($used1 (SelfPLN.Pooled $space $goal $n $used1)))))
                    ($barred (intersection-atom (SelfPLN.Barred) $used))
                    ($all (SelfPLN.SetBarred (StampUnion $before $barred)))
                    ($old (collapse (let $hit (translatePredicate (trie_lookup $answers $key $kept)) (superpose $kept))))
                    ($new (cons-atom ($n $r $barred) $old))
                    ($put (translatePredicate (trie_update $answers $key $new))))
                   $r)
             (let* ((($r $barred) (car-atom $known))
                    ($all (SelfPLN.SetBarred (StampUnion (SelfPLN.Barred) $barred))))
                   $r))))
(= (SelfPLN.Evidence $r) (case $r ((() ()) (($T $E $proof) $E))))
(= (SelfPLN.IsMark $e) (case $e (((here $w) True) ((aside $w) True) ((turned) True) ($other False))))
(= (SelfPLN.Barred) (let $get (translatePredicate (nb_getval SelfPLN.Barred $E)) $E))
(= (SelfPLN.SetBarred $E) (translatePredicate (nb_setval SelfPLN.Barred $E)))
; Whether evidence $E may still be used.  If not, this is recorded.
(= (SelfPLN.Free $E $used)
   (let $common (intersection-atom $E $used)
        (if (== $common ())
            True
            (let $all (SelfPLN.SetBarred (StampUnion (SelfPLN.Barred) $common)) False))))
(= (SelfPLN.Pooled $space $goal $n $used)
   (let* (($proofs (collapse (SelfPLN.Prove $space $goal $n 3 $used)))
          ($best (SelfPLN.Best $goal $proofs ())))
         (if (== $best ())
             ()
             (let* ((((stv $s $c) $E $proof) $best)
                    ($more (if (and (< $c 1.0) (SelfPLN.News $proofs $E))
                               (SelfPLN.Pooled $space $goal $n (StampUnion $used $E))
                               ())))
                   (if (== $more ())
                       $best
                       (let* ((($T2 $E2 $proof2) $more) ($T (Truth_Revision (stv $s $c) $T2)))
                             ($T (StampUnion $E $E2) (step pool $goal $T ($proof $proof2)))))))))

; Whether some proof uses evidence that is not in $E.
(= (SelfPLN.News $proofs $E)
   (if (== $proofs ())
       False
       (let (($T $E1 $proof) $rest) (decons-atom $proofs)
            (if (== (subtraction-atom $E1 $E) ()) (SelfPLN.News $rest $E) True))))

; The narrowest result first; the strength decides between equals.  The most confident would not do.  Of two results with
; intervals of the same width, the one nearer to one half has the higher confidence.  So a test that came out badly would
; lose against no test at all.
(= (SelfPLN.Best $goal $proofs $best)
   (if (== $proofs ())
       $best
       (let* (($p (car-atom $proofs)) ($rest (cdr-atom $proofs)))
             (SelfPLN.Best $goal $rest (if (SelfPLN.Better $goal $p $best) $p $best)))))
(= (SelfPLN.Better $goal ((stv $s $c) $E $proof) $best)
   (case $best ((() True)
                (((stv $s1 $c1) $E1 $proof1)
                 (let* (($d (SelfPLN.Doubt $goal (stv $s $c))) ($d1 (SelfPLN.Doubt $goal (stv $s1 $c1))))
                       (or (< $d $d1) (and (== $d $d1) (> $s $s1))))))))
(= (SelfPLN.Doubt $goal (stv $s $c))
   (case $goal
      (((Implication $F (Knows $k)) (- 1.0 $c))          ; its strength is a margin
       ($other (if (and (<= 0.0 $s) (<= $s 1.0)) (Deviation (stv $s $c)) 1.0)))))   ; PLN.inversion can go above 1

; Going from a question about one version to a question about another.  A direct comparison is never worse than a
; detour, so nothing is asked by way of a third version that could be asked directly.  This is recorded along with the
; used evidence: (here $w), the version now asked about, and (aside $x), one that is not to be asked on this path.
; And nobody has to ask whether a version does what it does itself.
(= (SelfPLN.Enter $space $goal $used)
   (case $goal
      (((Implication (Being $v) (As $v $S)) (barred $v))
       ((Implication (Being $v) (Not (As $v $S))) (barred $v))
       ((Not $S) (if (SelfPLN.Stated $space (Not $S)) $used (barred $S)))
       ((Implication $F (Not $S)) (if (SelfPLN.Stated $space (Not $S)) $used (barred $S)))
       ((Implication (Being $v) $S)
        (let $from (collapse (let (here $w) (superpose $used) $w))
             (if (== $from ($v))
                 $used
                 (if (is-member (aside $v) $used)
                     (barred $v)
                     (let $aside (collapse (let $w (superpose $from) (aside (SelfPLN.Near $space $w $v))))
                          (StampUnion (cons-atom (here $v) $aside) (filter-atom $used SelfPLN.NotHere)))))))
       ($other $used))))
(= (SelfPLN.NotHere $e) (case $e (((here $w) False) ($other True))))
; Whether $S occurs as a statement or as what follows from something.  There is no point in asking for (Not $S)
; otherwise.
(= (SelfPLN.Stated $space $S)
   (not (== (collapse (superpose
      ((match $space (Sentence ($S $T) $E) found)
       (match $space (Sentence ((Implication $F $S) $T) $E) found)
       (match $space (Sentence ((Implication $F (Implication $G $S)) $T) $E) found)
       (match $space (Sentence ((Implication $F (Implication $G (Implication $H $S))) $T) $E) found)))) ())))
; $w itself and the versions linked to it, apart from $v
(= (SelfPLN.Near $space $w $v) $w)
(= (SelfPLN.Near $space $w $v)
   (let $x (SelfPLN.Link $space $w) (if (== $x $v) (empty) $x)))
(= (SelfPLN.Link $space $w) (match $space (Sentence ((Implication (Being $w) (As $x $S)) $T) $E) $x))
(= (SelfPLN.Link $space $w) (match $space (Sentence ((Implication (Being $x) (As $w $S)) $T) $E) $x))
(= (SelfPLN.Link $space $w) (let $found (SelfPLN.Find $space () (Differ $x $w $m)) $x))

; The single proofs of $goal: it is given, or a rule concludes it, without a condition or under one.  $open limits the
; rules spent on a goal that still has variables, such as a link to some version not yet chosen.
(= (SelfPLN.Prove $space $goal $n $open $used) (SelfPLN.LookUp $space () $goal $used))
(= (SelfPLN.Prove $space $goal $n $open $used)
   (SelfPLN.ByRule $space () $goal $goal $n (if (is-ground $goal) 3 $open) $used))
(= (SelfPLN.Prove $space (Implication $F $S) $n $open $used)
   (SelfPLN.ByRule $space ($F) $S (Implication $F $S) $n (if (is-ground ($F $S)) 3 $open) $used))
(= (SelfPLN.ByRule $space $context $S $goal $n $open $used)
   (if (or (<= $n 0) (or (<= $open 0) (>= (SelfPLN.Count) (SelfPLN.Effort))))
       (empty)
       (match &self (Rule $name $premises ($S $truth))
          (let* (($used1 (SelfPLN.Care $space $name $goal $used))
                 (($E $proofs) (SelfPLN.Need $space $context (cdr-atom $premises) (- $n 1) (- $open 1) $used1 () ()))
                 ($T (SelfPLN.Value $truth)))
                ($T $E (step $name $goal $T $proofs))))))
; Two rules would waste effort.  To cross two links, cross one and then the other: compose is only for a link that was
; asked for as such and has not been measured.  And what PLN's inversion has turned around is not to be turned back.
(= (SelfPLN.Care $space $name $goal $used)
   (if (== $name compose)
       (if (and (is-ground $goal) (not (SelfPLN.Measured $space $goal))) (exclude-item (turned) $used) (empty))
       (if (== $name PLN.inversion)
           (if (is-member (turned) $used) (empty) (cons-atom (turned) $used))
           (exclude-item (turned) $used))))

(= (SelfPLN.Measured $space $goal)
   (case $goal
      (((Implication (Being $w) (As $v $S))
        (not (== (collapse (superpose
           ((match $space (Sentence ((Implication (Being $w) (As $v $S)) $T) $E) found)
            (match $space (Sentence ((Implication (Being $v) (As $w $S)) $T) $E) found)))) ())))
       ($other False))))

; The premises, one after the other.  Each has to rest on evidence that the others do not use.
(= (SelfPLN.Need $space $context $premises $n $open $used $E $proofs)
   (if (== $premises ())
       ($E $proofs)
       (let* (($p (car-atom $premises)) ($rest (cdr-atom $premises)))
             (case (SelfPLN.Kind $p)
                ((statement (let* ((($S $T) $p)
                                   (($T $E1 $proof) (SelfPLN.Show $space $context $S $n $open (StampUnion $used $E))))
                                  (SelfPLN.Need $space $context $rest $n $open $used (StampUnion $E $E1)
                                                (append $proofs ($proof)))))
                 (given     (let* (((Given ($S $T)) $p)
                                   (($T $E1 $proof) (SelfPLN.Law $space $context $S $n $open (StampUnion $used $E))))
                                  (SelfPLN.Need $space $context $rest $n $open $used (StampUnion $E $E1)
                                                (append $proofs ($proof)))))
                 (law       (let* (((Law ($S $T)) $p)
                                   (($T $E1 $proof) (SelfPLN.LookUp $space () $S (StampUnion $used $E))))
                                  (if (General $S)
                                      (SelfPLN.Need $space $context $rest $n $open $used (StampUnion $E $E1)
                                                    (append $proofs ($proof)))
                                      (empty))))
                 (base      (let* (((Base ($S $T)) $p)
                                   (($T $E1 $proof) (SelfPLN.Anyway $space $context $S $n $open $used)))
                                  (SelfPLN.Need $space $context $rest $n $open $used (StampUnion $E $E1)
                                                (append $proofs ($proof)))))
                 (condition (let (Where $condition) $p
                               (if (reduce $condition)
                                   (SelfPLN.Need $space $context $rest $n $open $used $E $proofs)
                                   (empty))))
                 (collection (let* (((All $x $inner $xs) $p)
                                    (($xs $E1) (SelfPLN.Collect $space $context $x $inner)))
                                   (if (SelfPLN.Free $E1 $used)
                                       (SelfPLN.Need $space $context $rest $n $open $used (StampUnion $E $E1) $proofs)
                                       (empty))))
                 (structure (match $space $p (SelfPLN.Need $space $context $rest $n $open $used $E $proofs)))
                 ($other    (empty)))))))

; A premise without variables is a question of its own.  One with variables is proved in every way there is.
(= (SelfPLN.Show $space () $S $n $open $used)
   (if (is-ground $S)
       (let $r (SelfPLN.Solve $space $S $n $used) (if (== $r ()) (empty) $r))
       (SelfPLN.Prove $space $S $n $open $used)))
(= (SelfPLN.Show $space ($F) $S $n $open $used) (SelfPLN.Show $space () (Implication $F $S) $n $open $used))
(= (SelfPLN.Show $space ($F) $S $n $open $used) (SelfPLN.General $space $F $S $used))
(= (SelfPLN.LookUp $space () $S $used)
   (let ($T $E) (SelfPLN.Find $space () $S)
        (if (SelfPLN.Free $E $used) ($T $E (given $S $T $E)) (empty))))
(= (SelfPLN.LookUp $space ($F) $S $used) (SelfPLN.LookUp $space () (Implication $F $S) $used))
(= (SelfPLN.LookUp $space ($F) $S $used) (SelfPLN.General $space $F $S $used))
; A premise marked Given.  What is found may have a price.  If it was found for another version it has to be carried
; over to this one, and if it is a law under a condition, (Implication $L (Implication $M $C)), $L has to be shown.
; What holds of a version where it differs from some other cannot be carried over: the next one differs elsewhere.
(= (SelfPLN.Law $space $context $S $n $open $used) (SelfPLN.LookUp $space $context $S $used))
(= (SelfPLN.Law $space ((Being $w)) $S $n $open $used)
   (let* (($found (unique-atom (collapse (match $space (Sentence ((Implication (Being $v) $S) $T) $E)
                                                       (if (or (== $v $w) (SelfPLN.IsCompared $S)) (empty) $S)))))
          ($S (superpose $found)))
         (if (is-ground $S) (SelfPLN.Show $space () (Implication (Being $w) $S) $n $open $used) (empty))))
(= (SelfPLN.IsCompared $S)
   (case $S
      (((Implication (As $x $X) $C) True)
       ((Implication (Not (As $x $X)) $C) True)
       ($other False))))
(= (SelfPLN.Law $space $context (Implication $M $C) $n $open $used)
   (let* ((($T1 $E1 $law) (SelfPLN.LookUp $space $context (Implication $L (Implication $M $C)) $used))
          (($Q $E2 $proof) (SelfPLN.Show $space $context $L $n $open (StampUnion $used $E1)))
          ($T (Truth_Cases $Q $T1 (stv 0.5 0.0))))
         ($T (StampUnion $E1 $E2) (step one-case (Implication $M $C) $T ($law $proof)))))
; A base rate: looked up if it can be, and otherwise inferred
(= (SelfPLN.Anyway $space $context $S $n $open $used)
   (let $found (collapse (SelfPLN.LookUp $space $context $S $used))
        (if (== $found ()) (SelfPLN.Show $space $context $S $n $open $used) (superpose $found))))
(= (SelfPLN.General $space $F $S $used)
   (let $r (SelfPLN.LookUp $space () $S $used) (if (Applies $F $S) $r (empty))))

; Print a proof, conclusion first, each premise indented under what it supports.
(= (SelfPLN.Print ($T $E $proof)) (SelfPLN.PrintAt 0 $proof))
(= (SelfPLN.PrintAt $depth (given $S $T $E)) (SelfPLN.PrintLine $depth $S $T (given $E)))
(= (SelfPLN.PrintAt $depth (step $name $S $T $proofs))
   (let* (($line (SelfPLN.PrintLine $depth $S $T (by $name)))
          ($rest (collapse (let $p (superpose $proofs) (SelfPLN.PrintAt (+ $depth 3) $p)))))
         True))
(= (SelfPLN.PrintLine $depth $S (stv $s $c) $how)
   (let $indent (translatePredicate (tab $depth)) (println! ($S (stv (Round3 $s) (Round3 $c)) $how))))
(= (Round3 $x) (/ (round-math (* $x 1000.0)) 1000.0))

; Put a list of atoms into a space.  The narrowest belief that a space holds about a statement.
(= (SelfPLN.Tell $space $atoms) (length (collapse (let $atom (superpose $atoms) (add-atom $space $atom)))))
(= (SelfPLN.Query $space $statement)
   (let $best (SelfPLN.Best $statement (collapse (match $space (Sentence ($statement $T) $E) ($T $E ()))) ())
        (if (== $best ()) () (let ($T $E $none) $best ($T $E)))))

; --- PLN's own rules as rule atoms.  They are read from their definitions in lib_pln, (= (|- premise premise)
; conclusion), when this file is loaded, and named after their truth functions: PLN.Deduction and so on.  A chain
; looks up one of the premises and may infer the other.  PLN's revision and modus ponens are not needed again, since
; pool and cases do their work.
(= (SelfPLN.Definition) (match &self (= (|- $p) ($S $T)) (($p) () ($S $T))))
(= (SelfPLN.Definition) (match &self (= (|- $p $q) ($S $T)) (($p $q) () ($S $T))))
(= (SelfPLN.Definition) (match &self (= (|- $p $q) (if $guard ($S $T) (empty))) (($p $q) ((Where $guard)) ($S $T))))
(= (SelfPLN.Order ($p) $test) (append $test ($p)))
(= (SelfPLN.Order ($p $q) $test)
   (if (is-expr (car-atom $p)) (append $test (cons-atom (Given $p) (append $test ($q)))) (empty)))
(= (SelfPLN.Order ($p $q) $test)
   (if (is-expr (car-atom $q)) (append $test (cons-atom (Given $q) (append $test ($p)))) (empty)))
(= (SelfPLN.Name $T)                                   ; from Truth_X to PLN.X
   (let* (($f (car-atom $T))
          ($split (translatePredicate (atomic_list_concat $parts Truth_ $f))))
         (atom_concat PLN. (second-from-pair $parts))))
(= (SelfPLN.Inner $S)                                  ; these rules work inside a context, not on the link from it
   (if (is-ground $S) (case $S (((Implication $F $X) (not (Context $F))) ($other True))) True))
(= (SelfPLN.TermsKnown $T) (not (== (collapse (map-atom $T SelfPLN.Known)) ())))
(= (SelfPLN.Known $x) (if (is-ground $x) (SelfPLN.Input $x) $x))
(= (SelfPLN.Adopt)
   (let* (($definitions (collapse (SelfPLN.Definition)))
          (($premises $guards ($S $T)) (superpose $definitions))
          ($name (SelfPLN.Name $T)))
         (if (or (== $name PLN.Revision) (and (== $name PLN.ModusPonens) (not (is-expr $S))))
             (empty)
             (let* (($inner (cons-atom SelfPLN.Inner ($S)))
                    ($known (cons-atom SelfPLN.TermsKnown ($T)))
                    ($test (if (== (filter-atom $T SelfPLN.IsTerm) ()) () ((Where $known))))
                    ($ordered (SelfPLN.Order $premises $test))
                    ($all (cons-atom , (cons-atom (Where $inner) (append $guards $ordered)))))
                   (add-atom &self (Rule $name $all ($S $T)))))))
!(length (collapse (SelfPLN.Adopt)))

;; ====================================================================== PART 4. THE SAME RULES IN PLN'S OWN REASONER
; PLN.Derive and PLN.Query apply (|- premise premise).  All rules with two premises, except one-case, since that
; reasoner has a modus ponens of its own:
(= (|- $p $q)
   (match &self (Rule $name (, $p1 $q1) ($S $T))
      (if (and (SelfPLN.Fits $p1 $p) (SelfPLN.Fits $q1 $q))
          (if (== $name one-case) (empty) ($S (reduce $T)))
          (empty))))
(= (SelfPLN.Fits $premise $p)
   (case $premise (((Given $p) True)
                   ((Law $p) (General (car-atom $p)))
                   ($p True)
                   ($other False))))
; Agreement used in the other direction.  (That reasoner would go on turning links round if it had the rule mirror.)
(= (|- ((Implication (Being $v) (As $w $S)) $Tau) ((Implication (Being $v) $S) $T))
   ((Implication (Being $w) $S) (Truth_Cross $Tau $T)))
; Reasoning by cases, two premises at a time.
(= (|- ((Implication $M $C) $T1) ((Implication (Not $M) $C) $T2)) ((Branches $M $C $T1 $T2) (stv 1.0 1.0)))
(= (|- ((Branches $M $C $T1 $T2) $one) ($M $Q)) ($C (Truth_Cases $Q $T1 $T2)))
; Retesting, also two premises at a time.
(= (|- ((Implication (Being $w) (Implication (Not (As $v $S)) $S)) $Tnew)
       ((Implication (Being $v) (Implication (Not (As $w $S)) $S)) $Told))
   ((Implication (Being $w) (Changed $v $S $Tnew $Told)) (stv 1.0 1.0)))
(= (|- ((Implication (Being $w) (Changed $v $S $Tnew $Told)) $one) ((Implication (Being $v) $S) $T))
   ((Implication (Being $w) (Changed $v $S $Tnew $Told $T)) (stv 1.0 1.0)))
(= (|- ((Implication (Being $w) (Changed $v $S $Tnew $Told $T)) $one) ((Implication (Being $w) (As $v $S)) $Tau))
   ((Implication (Being $w) $S) (Truth_Retest $Tau $T $Tnew $Told)))
; Context: whatever PLN can do with two statements it can do inside a self-state, or for one kind of case, and so on.
(= (|- ((Implication $F $P) $T1) ((Implication $F $Q) $T2))
   (if (Context $F) (SelfPLN.Inside $F ($P $T1) ($Q $T2)) (empty)))
(= (|- ((Implication $F $P) $T1) ($Q $T2))
   (if (and (Context $F) (or (Applies $F $Q) (== (car-atom $Q) Branches)))
       (SelfPLN.Inside $F ($P $T1) ($Q $T2))
       (empty)))
(= (SelfPLN.Inside $F $p $q)
   (let ($R $T) (superpose ((|- $p $q) (|- $q $p))) ((Implication $F $R) $T)))
(= (Context $F) (case $F (((Being $v) True) ((On $S) True) ((Reports $S) True) ((Sees $x) True) ($other False))))
