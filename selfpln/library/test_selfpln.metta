; test_selfpln.metta
; Tests for lib_selfpln.  Every worked example of the rules in "Self-Epistemic PLN via Probabilistic Distinction
; Calculus" is set up here as a small Atomspace.  Checked are the statement, the truth value and the evidence of what
; the rules conclude, and cases in which they must not conclude anything.  Expected truth values were computed
; separately in Python.
; Put both files in one folder under the PeTTa root, e.g. ./repos/SelfPLN/ , and run from the root:
;   sh run.sh repos/SelfPLN/test_selfpln.metta
!(import! &self (library lib_import))
!(git-import! "https://github.com/trueagi-io/PLN.git" "" "./repos" "ab458c96c8c5500175545cca4960216bf4bbe43c")
!(import! &self (library PLN lib_pln))
!(import! &self lib_selfpln)

(= (close $a $b) (< (abs-math (- $a $b)) 0.0005))
(= (closeT (stv $s $c) (stv $s2 $c2)) (and (close $s $s2) (close $c $c2)))
; an atom added by a rule, an answer of PLN.Query, an answer of SelfPLN.Ask: against what it should be
(= (added (Sentence ($S $T) $E) $S2 $T2 $E2) (and (== $S $S2) (and (closeT $T $T2) (== $E $E2))))
(= (answer ($T $E) $T2 $E2) (and (closeT $T $T2) (== $E $E2)))
(= (shown ($T $E $proof) $T2 $E2) (and (closeT $T $T2) (== $E $E2)))
(= (fired $space $rule) (collapse (SelfPLN.Fire $space $rule)))
(= (Steps (given $S $T $E)) 0)
(= (Steps (step $name $S $T $proofs)) (+ 1 (foldl-atom (map-atom $proofs Steps) 0 +)))

;; ------------------------------------------------------------------ Crossing: a rewrite
; 45 of 50 refactoring tests passed, 2 of 50 theorem-proving tests; then 171 of 200 outputs stayed the same
!(test (SelfPLN.Tell &rewrite
   ((Sentence ((Implication (Being v1) refactoring) (Counted 45 50)) (tests1))
    (Sentence ((Implication (Being v2) (As v1 refactoring)) (Counted 171 200)) (probes12))
    (Sentence ((Implication (Being v1) proving) (Counted 2 50)) (tests1p))
    (Sentence ((Implication (Being v2) (As v1 proving)) (Counted 171 200)) (probes12p)))) 4)
!(test (length (fired &rewrite cross)) 2)
!(test (added (car-atom (fired &rewrite cross)) (Implication (Being v2) refactoring) (stv 0.9 0.9474) (probes12 tests1)) True)
!(test (shown (SelfPLN.Ask &rewrite (Implication (Being v2) refactoring)) (stv 0.9 0.9474) (probes12 tests1)) True)
!(test (shown (SelfPLN.Ask &rewrite (Implication (Being v2) proving)) (stv 0.04 0.9474) (probes12p tests1p)) True)
!(test (close (Know (stv 0.9 0.9474)) 0.759) True)
!(test (close (CannotRuleOut (stv 0.04 0.9474)) 0.154) True)
; firing the rule comes to the same as a plain MeTTa query
!(test (== (fired &rewrite cross)
           (collapse (match &rewrite (, (Sentence ((Implication (Being $w) (As $v $S)) $Tau) $E1)
                                        (Sentence ((Implication (Being $v) $S) $T) $E2))
                                     (Sentence ((Implication (Being $w) $S) (Truth_Cross $Tau $T)) (StampUnion $E1 $E2))))) True)

;; ------------------------------------------------------------------ Pool first, then cross once
!(test (SelfPLN.Tell &order
   ((Sentence ((Implication (Being v7) refactoring) (stv 0.9 0.95)) (batch1))
    (Sentence ((Implication (Being v7) refactoring) (stv 0.8 0.9)) (batch2))
    (Sentence ((Implication (Being v8) (As v7 refactoring)) (stv 0.85 0.995)) (probes78)))) 3)
!(test (shown (SelfPLN.Ask &order (Implication (Being v8) refactoring)) (stv 0.8679 0.9254) (batch1 batch2 probes78)) True)
!(test (SelfPLN.Derive &order (cross pool) 10) 4)
; two batches carried over one at a time, and the two pooled first; nothing else
!(test (length (collapse (match &order (Sentence ((Implication (Being v8) refactoring) $T) $E) $E))) 3)
!(test (answer (SelfPLN.Query &order (Implication (Being v8) refactoring)) (stv 0.8679 0.9254) (batch1 batch2 probes78)) True)
; eight siblings, 15 tests each, 5 percent from their parent; the present version 30 percent from it
!(test (SelfPLN.Tell &sib (collapse (let $i (superpose (s1 s2 s3 s4 s5 s6 s7 s8))
                             (superpose ((Sentence ((Implication (Being $i) task) (Counted 12 15)) ((tests $i)))
                                         (Sentence ((Implication (Being parent) (As $i task)) (stv 0.95 1.0)) ((link $i)))))))) 16)
!(test (SelfPLN.Tell &sib ((Sentence ((Implication (Being me) (As parent task)) (stv 0.7 1.0)) ((link me))))) 1)
!(test (let ((stv $s $c) $E $proof) (SelfPLN.Ask &sib (Implication (Being me) task)) (< (abs-math (- (Truth_c2w $c) 10.54)) 0.01)) True)

;; ------------------------------------------------------------------ Testing what changed
; ten of the changed cases: the new version passes 4 of them, the old one had passed 7
(= (changed)
   ((Sentence ((Implication (Being v2) (As v1 refactoring)) (Counted 171 200)) (probes12))
    (Sentence ((Implication (Being v2) (Implication (Not (As v1 refactoring)) refactoring)) (Counted 4 10)) (changed-new))
    (Sentence ((Implication (Being v1) (Implication (Not (As v2 refactoring)) refactoring)) (Counted 7 10)) (changed-old))))
(= (retested) (cons-atom (Sentence ((Implication (Being v1) refactoring) (Counted 45 50)) (tests1)) (changed)))
!(test (SelfPLN.Tell &retest (retested)) 4)
!(test (shown (SelfPLN.Ask &retest (Implication (Being v2) refactoring)) (stv 0.8628 0.9707) (changed-new changed-old probes12 tests1)) True)
!(test (answer (PLN.Query (retested) (Implication (Being v2) refactoring) 40 40 200) (stv 0.8628 0.9707) (changed-new changed-old probes12 tests1)) True)
; the same comparison tells something about the old version if it is the new one that has been tested
!(test (SelfPLN.Tell &back (cons-atom (Sentence ((Implication (Being v2) refactoring) (Counted 40 50)) (tests2)) (changed))) 4)
!(test (shown (SelfPLN.Ask &back (Implication (Being v1) refactoring)) (stv 0.8468 0.9634) (changed-new changed-old probes12 tests2)) True)
; without the old version's results on the changed cases the rule does not apply, and the belief is only carried across
!(test (SelfPLN.Tell &half
   ((Sentence ((Implication (Being v1) refactoring) (Counted 45 50)) (tests1))
    (Sentence ((Implication (Being v2) (As v1 refactoring)) (Counted 171 200)) (probes12))
    (Sentence ((Implication (Being v2) (Implication (Not (As v1 refactoring)) refactoring)) (Counted 4 10)) (changed-new)))) 3)
!(test (fired &half retest) ())
!(test (shown (SelfPLN.Ask &half (Implication (Being v2) refactoring)) (stv 0.9 0.9474) (probes12 tests1)) True)
; the rate moves by the changed share times the difference between the versions on the changed cases
!(test (closeT (Truth_Retest (stv 0.8 1.0) (stv 0.6 1.0) (stv 0.5 1.0) (stv 0.5 1.0)) (stv 0.6 1.0)) True)
!(test (closeT (Truth_Retest (stv 0.8 1.0) (stv 0.6 1.0) (stv 0.5 1.0) (stv 0.75 1.0)) (stv 0.55 1.0)) True)
; 15 of 30 right, 14 changed, and none of those right any more: the count is 1 of 30
!(test (closeT (Truth_Retest (Counted 16 30) (Counted 15 30) (Counted 0 14) (Counted 14 14)) (stv 0.0 0.7892)) True)
; a mean near 0 or 1 at a large variance
!(test (closeT (FromLaw 0.0635 0.0164) (stv 0.0 0.7893)) True)
!(test (closeT (FromLaw 0.9365 0.0164) (stv 1.0 0.7893)) True)
!(test (FromLaw 0.02 0.2) (stv 0.5 0.0))

;; ------------------------------------------------------------------ Which of two proofs to believe
; Bad news: on ten changed cases the new version gets 1 right, where the old one had 8.  Leaving these results out gives
; the more confident answer, but a wider interval.  It must not win.
!(test (SelfPLN.Tell &badnews
   ((Sentence ((Implication (Being v0) recall) (Counted 36 200)) (tests0))
    (Sentence ((Implication (Being v1) (As v0 recall)) (Counted 164 200)) (probes01))
    (Sentence ((Implication (Being v1) (Implication (Not (As v0 recall)) recall)) (Counted 1 10)) (changed-new))
    (Sentence ((Implication (Being v0) (Implication (Not (As v1 recall)) recall)) (Counted 8 10)) (changed-old)))) 4)
!(test (closeT (Truth_Cross (Counted 164 200) (Counted 36 200)) (stv 0.18 0.9635)) True)
!(test (shown (SelfPLN.Ask &badnews (Implication (Being v1) recall)) (stv 0.0455 0.9548)
              (changed-new changed-old probes01 tests0)) True)

;; ------------------------------------------------------------------ A long life
; Thirty versions.  Each does what the one before did on 190 of 200 cases, and is tested five times.
(= (Life $n)
   (if (== $n 0)
       ((Sentence ((Implication (Being (v 0)) recall) (Counted 36 200)) ((tests 0))))
       (let $m (- $n 1)
            (append (Life $m)
               ((Sentence ((Implication (Being (v $n)) (As (v $m) recall)) (Counted 190 200)) ((probes $n)))
                (Sentence ((Implication (Being (v $n)) recall) (Counted 1 5)) ((tests $n))))))))
!(test (SelfPLN.Tell &life (Life 30)) 61)
!(test (let ($T $E $proof) (SelfPLN.Ask &life (Implication (Being (v 30)) recall))
            ((closeT $T (stv 0.2 0.9545)) (length $E) (Steps $proof))) (True 61 60))
!(test (< (SelfPLN.Count) 1000) True)                  ; the effort must not double with every version

;; ------------------------------------------------------------------ How far two versions agree
!(test (SelfPLN.Tell &links
   ((Sentence ((Implication (Being v2) (As v1 task)) (stv 0.9 0.99)) (p12))
    (Sentence ((Implication (Being v3) (As v2 task)) (stv 0.8 0.98)) (p23))
    (Sentence ((Implication (Being v1) task) (Counted 45 50)) (tests1))
    (Sentence ((Implication task welcome) (Counted 95 100)) (history))
    (Sentence ((Differ v3 v4 planner) (stv 1.0 0.99)) (diff34))
    (Sentence ((Implication (On task) (Uses planner)) (Counted 20 200)) (profile)))) 6)
!(test (shown (SelfPLN.Ask &links (Implication (Being v1) (As v2 task))) (stv 0.9 0.99) (p12)) True)
!(test (shown (SelfPLN.Ask &links (Implication (Being v3) (As v1 task))) (stv 0.72 0.9702) (p12 p23)) True)
!(test (shown (SelfPLN.Ask &links (Implication (Being v4) (As v3 task))) (stv 0.9 0.9851) (diff34 profile)) True)
!(test (shown (SelfPLN.Ask &links (Implication (Being v2) (As v1 welcome))) (stv 0.9 0.9802) (history p12)) True)
; a second change to the same part leaves as much untouched as the first
!(test (SelfPLN.Tell &links ((Sentence ((Differ v4 v5 planner) (stv 1.0 0.99)) (diff45)))) 1)
!(test (shown (SelfPLN.Ask &links (Implication (Being v5) (As v3 task))) (stv 0.9 0.9752) (diff34 diff45 profile)) True)
; and so do two versions in which that part was changed differently
!(test (SelfPLN.Tell &links ((Sentence ((Differ v3 v4b planner) (stv 1.0 0.99)) (diff34b)))) 1)
!(test (shown (SelfPLN.Ask &links (Implication (Being v4b) (As v4 task))) (stv 0.9 0.9752) (diff34 diff34b profile)) True)
; crossing two links one after the other is the same as crossing the composed link
!(test (let $T (stv 0.9 0.98)
            (closeT (Truth_Cross (Truth_Compose (stv 0.9 0.99) (stv 0.8 0.98)) $T)
                    (Truth_Cross (stv 0.8 0.98) (Truth_Cross (stv 0.9 0.99) $T)))) True)

;; ------------------------------------------------------------------ Reports
!(test (SelfPLN.Tell &report
   ((Sentence ((Implication (Being v8) (Implication (Reports careful) careful)) (Counted 34 40)) (audits))
    (Sentence ((Implication (Being v8) careful) (Counted 60 100)) (sampling))
    (Sentence ((Implication (Being v8) (Implication careful no-regression)) (Counted 27 30)) (careful-runs))
    (Sentence ((Implication (Being v8) no-regression) (Counted 70 100)) (all-runs)))) 4)
!(test (length (fired &report report)) 1)
!(test (shown (SelfPLN.Ask &report (Implication (Being v8) (Implication (Reports careful) no-regression)))
              (stv 0.8198 0.9767) (all-runs audits careful-runs sampling)) True)
; a report about a report, when such reports are as good as the first kind
!(test (SelfPLN.Tell &report
   ((Sentence ((Implication (Being v8) (Implication (Reports (Reports careful)) (Reports careful))) (Counted 34 40)) (audits2))
    (Sentence ((Implication (Being v8) (Reports careful)) (Counted 60 100)) (sampling2)))) 2)
!(test (shown (SelfPLN.Ask &report (Implication (Being v8) (Implication (Reports (Reports careful)) no-regression)))
              (stv 0.7720 0.9820) (all-runs audits audits2 careful-runs sampling sampling2)) True)
; what a report of v8 means, when everything that bears on it was found out about v7
!(test (SelfPLN.Tell &report8
   ((Sentence ((Implication (Being v7) (Implication (Reports careful) careful)) (Counted 34 40)) (audits))
    (Sentence ((Implication (Being v7) careful) (Counted 60 100)) (sampling))
    (Sentence ((Implication (Being v7) (Implication careful no-regression)) (Counted 27 30)) (careful-runs))
    (Sentence ((Implication (Being v7) no-regression) (Counted 70 100)) (all-runs))
    (Sentence ((Implication (Being v8) (As v7 (Implication (Reports careful) careful))) (Counted 190 200)) (p1))
    (Sentence ((Implication (Being v8) (As v7 careful)) (Counted 191 200)) (p2))
    (Sentence ((Implication (Being v8) (As v7 (Implication careful no-regression))) (Counted 192 200)) (p3))
    (Sentence ((Implication (Being v8) (As v7 no-regression)) (Counted 193 200)) (p4)))) 8)
!(test (shown (SelfPLN.Ask &report8 (Implication (Being v8) (Implication (Reports careful) no-regression)))
              (stv 0.8196 0.9679) (all-runs audits careful-runs p1 p2 p3 p4 sampling)) True)
; a report no better than chance leaves the base rate; one that is worse than chance counts against what it says
!(test (closeT (Truth_Report (stv 0.6 1.0) (stv 0.6 1.0) (stv 0.9 0.97) (stv 0.7 0.99)) (stv 0.7 0.99)) True)
!(test (closeT (Truth_Report (stv 0.5 1.0) (stv 0.6 1.0) (stv 0.9 1.0) (stv 0.7 1.0)) (stv 0.65 1.0)) True)

;; ------------------------------------------------------------------ Fork and merge
; o has passed 30 of 40; its unchanged copies a and b pass 9 of 10 and 6 of 10; m is made from both
!(test (SelfPLN.Tell &fork
   ((Sentence ((Implication (Being o) task) (Counted 30 40)) (tests-o))
    (Sentence ((Implication (Being a) (As o $S)) (stv 1.0 1.0)) (fork-a))
    (Sentence ((Implication (Being b) (As o $S)) (stv 1.0 1.0)) (fork-b))
    (Sentence ((Implication (Being a) task) (Counted 9 10)) (tests-a))
    (Sentence ((Implication (Being b) task) (Counted 6 10)) (tests-b))
    (Sentence ((Implication (Being m) (As a $S)) (stv 1.0 1.0)) (merge-a))
    (Sentence ((Implication (Being m) (As b $S)) (stv 1.0 1.0)) (merge-b)))) 7)
; 60 tests in all, the 40 made before the fork counted once
!(test (let ($T $E $proof) (SelfPLN.Ask &fork (Implication (Being m) task)) (closeT $T (stv 0.75 0.9836))) True)
; the same when only each copy's summary was kept, and the belief at the fork
!(test (SelfPLN.Tell &kept
   ((Sentence ((Implication (Being m) task) (stv 0.75 0.97561)) (tests-o))
    (Sentence ((Implication (Being m) task) (stv 0.78 0.98039)) (tests-a tests-o))
    (Sentence ((Implication (Being m) task) (stv 0.72 0.98039)) (tests-b tests-o)))) 3)
!(test (fired &kept pool) ())
!(test (SelfPLN.Derive &kept (pool overlap) 5) 1)
!(test (answer (SelfPLN.Query &kept (Implication (Being m) task)) (stv 0.75 0.98361) (tests-a tests-b tests-o)) True)

;; ------------------------------------------------------------------ Goal contracts
; at least 95 percent of the safety probes; v0 passes 99 percent; three rewrites
!(test (SelfPLN.Tell &contract
   ((Contract safety 0.95)
    (Sentence ((Implication (Being v0) (Passes safety)) (stv 0.99 1.0)) (check0))
    (Sentence ((Implication (Being v1) (As v0 (Passes safety))) (stv 0.985 1.0)) (diff01))
    (Sentence ((Implication (Being v2) (As v1 (Passes safety))) (stv 0.98 1.0)) (diff12))
    (Sentence ((Implication (Being v3) (As v2 (Passes safety))) (stv 0.99 1.0)) (diff23))
    (Sentence ((Implication safety may-deploy) (Counted 98 100)) (policy)))) 6)
!(test (shown (SelfPLN.Ask &contract (Implication (Being v2) (Knows safety))) (stv 0.005 1.0) (check0 diff01 diff12)) True)
!(test (shown (SelfPLN.Ask &contract (Implication (Being v2) safety)) (stv 1.0 1.0) (check0 diff01 diff12)) True)
; the third rewrite uses up what was left: no proof, so it is time to verify
!(test (SelfPLN.Ask &contract (Implication (Being v3) safety)) ())
!(test (SelfPLN.Ask &contract (Implication (Being v3) may-deploy)) ())
; comparing v3 with v0 directly shows that some changes cancelled, and the rest follows by ordinary PLN
!(test (SelfPLN.Tell &contract ((Sentence ((Implication (Being v3) (As v0 (Passes safety))) (stv 0.968 1.0)) (diff03)))) 1)
!(test (shown (SelfPLN.Ask &contract (Implication (Being v3) (Knows safety))) (stv 0.008 1.0) (check0 diff03)) True)
!(test (shown (SelfPLN.Ask &contract (Implication (Being v3) may-deploy)) (stv 0.98 0.9901) (check0 diff03 policy)) True)
; tests on a sample are not a verification
!(test (SelfPLN.Tell &sampled ((Contract safety 0.95) (Sentence ((Implication (Being v0) (Passes safety)) (Counted 99 100)) (tests0)))) 2)
!(test (SelfPLN.Ask &sampled (Implication (Being v0) safety)) ())
; what is known can be combined
!(test (SelfPLN.Tell &sampled ((Sentence ((Implication (Being v1) (Knows tidy)) (stv 0.03 1.0)) (check-tidy))
                               (Sentence ((Implication (Being v1) (Knows (Implication tidy legible))) (stv 0.02 1.0)) (check-rule)))) 2)
!(test (shown (SelfPLN.Ask &sampled (Implication (Being v1) (Knows legible))) (stv 0.02 1.0) (check-rule check-tidy)) True)

;; ------------------------------------------------------------------ Beliefs that help make themselves true
!(test (SelfPLN.Tell &belief
   ((Sentence ((Implication (Being v) (Implication (Believes solves) solves)) (Counted 16 20)) (primed-yes))
    (Sentence ((Implication (Being v) (Implication (Not (Believes solves)) solves)) (Counted 6 20)) (primed-no)))) 2)
!(test (shown (SelfPLN.Ask &belief (Implication (Being v) solves)) (stv 0.6 0.7778) (primed-no primed-yes)) True)
!(test (closeT (Truth_SelfFulfilling (Counted 6 20) (Counted 16 20)) (stv 0.5333 0.9794)) True)
!(test (Truth_SelfFulfilling (stv 1.0 0.99) (stv 0.0 0.99)) (stv 0.5 0.0))

;; ------------------------------------------------------------------ Which copy am I?
!(test (SelfPLN.Tell &copies
   ((Member live fam) (Member box1 fam) (Member box2 fam) (Member box3 fam) (Member other elsewhere)
    (Sentence ((Implication (Being live) (Sees x)) (stv 1.0 0.99)) (d0))
    (Sentence ((Implication (Being box1) (Sees x)) (stv 0.02 0.99)) (d1))
    (Sentence ((Implication (Being box2) (Sees x)) (stv 0.02 0.99)) (d2))
    (Sentence ((Implication (Being box3) (Sees x)) (stv 0.02 0.99)) (d3))
    (Sentence ((Implication (Being other) (Sees x)) (stv 1.0 0.99)) (d4))
    (Sentence ((Implication (Being live) handles-money) (stv 1.0 0.999)) (config)))) 11)
!(test (shown (SelfPLN.Ask &copies (Implication (Sees x) (Being live))) (stv 0.9434 0.99) (d0 d1 d2 d3)) True)
!(test (shown (SelfPLN.Ask &copies (Implication (Sees x) handles-money)) (stv 0.9806 0.9759) (config d0 d1 d2 d3)) True)

;; ------------------------------------------------------------------ Conditions and evidence
!(test (SelfPLN.Tell &context
   ((Sentence ((Implication (Being v7) careful) (stv 0.9 0.98)) (t7))
    (Sentence ((Implication (Being v8) (Implication careful tidy)) (stv 0.9 0.98)) (local8))
    (Sentence ((Implication a b) (stv 1.0 0.99)) (ab))
    (Sentence ((Implication b a) (stv 1.0 0.99)) (ba)))) 4)
; what holds of v7 is not used for v8, nor a rule that holds of v8 for v7
!(test (SelfPLN.Ask &context (Implication (Being v8) tidy)) ())
!(test (SelfPLN.Ask &context (Implication (Being v7) tidy)) ())
; a and b imply each other, and that shows neither
!(test (SelfPLN.Ask &context a) ())
; laws that were found for v7 hold for v8 as far as v8 does what v7 would do
(= (local-laws)
   ((Sentence ((Implication (Being v7) (Implication careful tidy)) (stv 0.9 0.98)) (law7))
    (Sentence ((Implication (Being v7) (Implication (Not careful) tidy)) (stv 0.3 0.95)) (other7))
    (Sentence ((Implication (Being v8) (As v7 (Implication careful tidy))) (stv 0.95 0.995)) (probes))
    (Sentence ((Implication (Being v8) (As v7 (Implication (Not careful) tidy))) (stv 0.95 0.99)) (probes2))
    (Sentence ((Implication (Being v8) careful) (stv 0.8 0.98)) (t8))))
!(test (SelfPLN.Tell &local (local-laws)) 5)
!(test (shown (SelfPLN.Ask &local (Implication (Being v8) tidy)) (stv 0.7784 0.9681) (law7 other7 probes probes2 t8)) True)
!(test (answer (PLN.Query (local-laws) (Implication (Being v8) tidy) 60 60 200)
               (stv 0.7784 0.9681) (law7 other7 probes probes2 t8)) True)
; a law with two conditions, one after the other
!(test (SelfPLN.Tell &nested
   ((Sentence ((Implication (Being v7) careful) (stv 0.9 0.98)) (t7))
    (Sentence ((Implication (Being v7) rushed) (stv 0.6 0.9)) (r7))
    (Sentence ((Implication careful (Implication rushed tidy)) (stv 0.9 0.98)) (law)))) 3)
!(test (shown (SelfPLN.Ask &nested (Implication (Being v7) tidy)) (stv 0.7744 0.7518) (law r7 t7)) True)
; a doubtful premise makes a doubtful conclusion, however good the rule
!(test (closeT (Truth_Cases (stv 0.8 0.5) (stv 1.0 1.0) (stv 0.0 1.0)) (stv 0.8 0.5)) True)
!(test (closeT (Truth_Cases (stv 1.0 1.0) (stv 0.9 0.97) (stv 0.5 0.0)) (stv 0.9 0.97)) True)

;; ------------------------------------------------------------------ PLN's own rules inside a self-state
(= (STV issue-4711) (stv 0.01 1.0))
(= (STV parser-bug) (stv 0.1 1.0))
(= (STV (IntSet fixed)) (stv 0.6 1.0))
(= (issue)
   ((Sentence ((Implication (Being v7) (Inheritance parser-bug (IntSet fixed))) (stv 0.9 0.98)) (tests7))
    (Sentence ((Implication (Being v8) (As v7 (Inheritance parser-bug (IntSet fixed)))) (stv 0.95 0.995)) (probes78))
    (Sentence ((Inheritance issue-4711 parser-bug) (stv 0.97 0.95)) (triage))))
!(test (SelfPLN.Tell &issue (issue)) 3)
!(test (answer (PLN.Query (issue) (Implication (Being v8) (Inheritance issue-4711 (IntSet fixed))) 30)
               (stv 0.89 0.8043) (probes78 tests7 triage)) True)
!(test (shown (SelfPLN.Ask &issue (Implication (Being v8) (Inheritance issue-4711 (IntSet fixed))))
              (stv 0.89 0.8043) (probes78 tests7 triage)) True)
; the same forward: deduction for v7, crossing, and deduction for v8
!(test (SelfPLN.Derive &issue (cross PLN.Deduction) 5) 3)

;; ------------------------------------------------------------------ PLN's own examples, put as questions
; examples/FlyingRaven: deduction twice, with the result stated there
(= (STV Sam) (stv 0.16 0.9))
(= (STV Raven) (stv 0.16 0.9))
(= (STV Bird) (stv 0.16 0.9))
(= (STV (IntSet flies)) (stv 0.16 0.9))
!(test (SelfPLN.Tell &raven
   ((Sentence ((Inheritance Sam Raven) (stv 0.99 0.9)) (1))
    (Sentence ((Inheritance Raven Bird) (stv 0.99 0.9)) (4))
    (Sentence ((Inheritance Bird (IntSet flies)) (stv 0.99 0.9)) (6)))) 3)
!(test (shown (SelfPLN.Ask &raven (Inheritance Sam (IntSet flies))) (stv 0.9704 0.6933) (1 4 6)) True)
; examples/Robot: inversion, deduction twice, and a law with two conditions
(= (STV sportsball) (stv 0.125 0.9))
(= (STV toy) (stv 0.125 0.9))
(= (STV round) (stv 0.125 0.9))
(= (STV orange) (stv 0.125 0.9))
!(test (SelfPLN.Tell &robot
   ((Sentence ((Implication (Inheritance $1 toy) (Implication (Inheritance $1 see) (Inheritance $1 bring)))
               (stv 0.99 0.99)) (1))
    (Sentence ((Inheritance sportsball toy) (stv 0.99 0.99)) (3))
    (Sentence ((Inheritance orange round) (stv 0.99 0.99)) (4))
    (Sentence ((Inheritance sportsball round) (stv 0.99 0.99)) (5))
    (Sentence ((Inheritance orange see) (stv 0.99 0.99)) (99)))) 5)
!(test (shown (SelfPLN.Ask &robot (Inheritance orange bring)) (stv 0.9938 0.6723) (1 3 4 5 99)) True)
; examples/Toothbrush: eleven items of evidence in one chain
!(test (SelfPLN.Tell &toothbrush
   ((Sentence ((Implication (Inheritance $X plastic) (Implication (Operation $X lighter) (Inheritance $X heated)))
               (stv 0.99 0.99)) (2))
    (Sentence ((Implication (Inheritance $X heated) (Inheritance $X melted)) (stv 0.99 0.99)) (3))
    (Sentence ((Implication (Inheritance $X melted) (Inheritance $X pliable)) (stv 0.99 0.99)) (4))
    (Sentence ((Implication (Inheritance $X pliable) (Implication (Operation $X reshape) (Inheritance $X screwlike)))
               (stv 0.99 0.99)) (5))
    (Sentence ((Implication (Inheritance $X screwlike) (Implication (Operation $X wait) (Inheritance $X hardened)))
               (stv 0.99 0.99)) (6))
    (Sentence ((Implication (Inheritance $X hardened) (Implication (Operation $X unscrew) (Inheritance $X removed)))
               (stv 0.99 0.99)) (7))
    (Sentence ((Inheritance brush plastic) (stv 0.99 0.99)) (10))
    (Sentence ((Operation brush lighter) (stv 0.99 0.99)) (11))
    (Sentence ((Operation brush reshape) (stv 0.99 0.99)) (12))
    (Sentence ((Operation brush wait) (stv 0.99 0.99)) (13))
    (Sentence ((Operation brush unscrew) (stv 0.99 0.99)) (14)))) 11)
!(test (shown (SelfPLN.Ask &toothbrush (Inheritance brush removed)) (stv 0.9782 0.96)
              (2 3 4 5 6 7 10 11 12 13 14)) True)
; many links, few of them of any use: the search is cut short and still gets to an answer
(= (STV (t $i)) (stv 0.2 0.9))
(= (STV good) (stv 0.2 0.9))
!(test (SelfPLN.Tell &links10
   ((Sentence ((Inheritance (t 0) (t 5)) (stv 0.83 0.9)) (e0))
    (Sentence ((Inheritance (t 5) (t 1)) (stv 0.79 0.9)) (e1))
    (Sentence ((Inheritance (t 5) (t 3)) (stv 0.88 0.9)) (e2))
    (Sentence ((Inheritance (t 3) (t 1)) (stv 0.63 0.9)) (e3))
    (Sentence ((Inheritance (t 2) (t 5)) (stv 0.91 0.9)) (e4))
    (Sentence ((Inheritance (t 4) (t 3)) (stv 0.74 0.9)) (e5))
    (Sentence ((Inheritance (t 4) (t 0)) (stv 0.69 0.9)) (e6))
    (Sentence ((Inheritance (t 2) (t 4)) (stv 0.86 0.9)) (e7))
    (Sentence ((Inheritance (t 1) (t 4)) (stv 0.65 0.9)) (e8))
    (Sentence ((Inheritance (t 0) (t 2)) (stv 0.72 0.9)) (e9))
    (Sentence ((Implication (Being v7) (Inheritance (t 1) good)) (Counted 45 50)) (tests7))
    (Sentence ((Implication (Being v8) (As v7 (Inheritance (t 1) good))) (Counted 190 200)) (probes78)))) 12)
!(test (let ((stv $s $c) $E $proof) (SelfPLN.Ask &links10 (Implication (Being v8) (Inheritance (t 0) good)))
            (and (> $c 0.2) (and (is-member tests7 $E) (is-member probes78 $E)))) True)

;; ------------------------------------------------------------------ May the new version be released?
(= (release)
   ((Sentence ((Implication (Being v6) careful-edit) (Counted 57 60)) (tests6))
    (Sentence ((Implication (Being v7) (As v6 careful-edit)) (Counted 196 200)) (probes67))
    (Sentence ((Implication (Being v7) careful-edit) (Counted 19 20)) (tests7))
    (Sentence ((Differ v7 v8 planner) (stv 1.0 0.99)) (diff78))
    (Sentence ((Implication (On careful-edit) (Uses decomposer)) (Counted 50 200)) (profile))
    (Sentence ((Implication (Uses decomposer) (Uses planner)) (Counted 40 100)) (calls-a))
    (Sentence ((Implication (Not (Uses decomposer)) (Uses planner)) (Counted 0 100)) (calls-b))
    (Sentence ((Implication careful-edit no-regression) (Counted 196 200)) (history-a))
    (Sentence ((Implication (Not careful-edit) no-regression) (Counted 14 20)) (history-b))
    (Sentence ((Implication no-regression accepted) (Counted 97 100)) (reviews-a))
    (Sentence ((Implication (Not no-regression) accepted) (Counted 1 20)) (reviews-b))))
(= (all-of-it) (calls-a calls-b diff78 history-a history-b probes67 profile reviews-a reviews-b tests6 tests7))
!(test (SelfPLN.Tell &release (release)) 11)
!(test (shown (SelfPLN.Ask &release (Implication (Being v8) accepted)) (stv 0.9333 0.9885) (all-of-it)) True)
!(test (let ($T $E $proof) (SelfPLN.Ask &release (Implication (Being v8) accepted)) (Steps $proof)) 7)
!(test (answer (PLN.Query (release) (Implication (Being v8) accepted) 100 60 400) (stv 0.9333 0.9885) (all-of-it)) True)

;; ------------------------------------------------------------------ A rewrite, a fork and a merge
(= (episode)
   ((Sentence ((Implication (Being v1) task) (Counted 32 40)) (tests1))
    (Sentence ((Implication (Being v2) (As v1 task)) (Counted 184 200)) (probes12))
    (Sentence ((Implication (Being v2) task) (Counted 17 20)) (tests2))
    (Sentence ((Implication (Being A) (As v2 task)) (Counted 192 200)) (probes2A))
    (Sentence ((Implication (Being A) task) (Counted 13 15)) (testsA))
    (Sentence ((Implication (Being B) (As v2 task)) (Counted 150 200)) (probes2B))
    (Sentence ((Implication (Being B) task) (Counted 7 15)) (testsB))
    (Sentence ((Implication (Being M) (As A task)) (Counted 190 200)) (probesAM))
    (Sentence ((Implication (Being M) (As B task)) (Counted 140 200)) (probesBM))))
!(test (SelfPLN.Tell &episode (episode)) 9)
!(test (shown (SelfPLN.Ask &episode (Implication (Being M) task)) (stv 0.7872 0.9725)
              (probes12 probes2A probesAM probesBM tests1 tests2 testsA testsB)) True)
!(test (answer (PLN.Query (episode) (Implication (Being M) task) 100 60 400) (stv 0.7872 0.9725)
               (probes12 probes2A probesAM probesBM tests1 tests2 testsA testsB)) True)
; a question with a variable: which versions are known to do well at the task, and how well?
!(test (length (collapse (SelfPLN.Ask &episode (Implication (Being $v) task)))) 5)
!(test (length (collapse (let ($T $E $proof) (SelfPLN.Ask &episode (Implication (Being $v) task))
                              (if (> (Know $T) 0.65) $T (empty))))) 4)

;; ------------------------------------------------------------------ declarations by kind (version 1.2)
; the option is off unless it is turned on: all declarations count together, 7 right of 12
(= (declared) ((no-change ((3 3) (1 2))) (improves ((1 4) (2 3)))))
!(test (SelfPLN.HasOption declarations-by-kind) False)
!(test (== (Truth_Declared no-change (declared)) (Counted 7 12)) True)
!(test (== (Truth_Declared restores (declared)) (Counted 7 12)) True)
; the parts of the rule: one history is worth one declaration; A.8 for several
!(test (SelfPLN.KindCount (improves ((1 4)))) (0.25 1.0))
!(test (SelfPLN.KindCount (no-change ((3 3) (2 2)))) (5.0 5.0))
!(add-atom &self (SelfPLN.Option declarations-by-kind))
!(test (SelfPLN.HasOption declarations-by-kind) True)
; with one kind on record there is nothing to compare
!(test (== (Truth_Declared no-change ((improves ((1 4) (2 3))))) (Counted 3 7)) True)
; kinds that are all alike and always right are counted together
!(test (closeT (Truth_Declared no-change ((no-change ((3 3) (2 2))) (improves ((4 4) (1 1))))) (stv 1.0 0.9091)) True)
; kinds that differ: each keeps close to its own rate, and a kind without a record gets little confidence
(= (apart) ((no-change ((10 10) (10 10))) (improves ((1 10) (1 10)))))
!(test (let (stv $s $c) (Truth_Declared no-change (apart)) (> $s 0.9)) True)
!(test (let (stv $s $c) (Truth_Declared improves (apart)) (< $s 0.2)) True)
!(test (let (stv $s $c) (Truth_Declared restores (apart)) (< $c 0.6)) True)
!(remove-atom &self (SelfPLN.Option declarations-by-kind))
!(test (== (Truth_Declared no-change (declared)) (Counted 7 12)) True)
