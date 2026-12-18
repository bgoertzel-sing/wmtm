#!/usr/bin/env python3
"""WP4 inventory extractor, group e07 (M-04 / E-07 contradiction and correction retirement).

    python3 extract_e07.py <wmtm worktree>            -> CSV on stdout
    python3 extract_e07.py <wmtm worktree> --json     -> histories JSON on stdout

Read only. Stdlib only. Reads repo files from the worktree, other branches via git show,
and /srv/hive-evidence directly. Outcome = current_right (new value in LTM and old value not),
the measure used by analyze_seeded.py / analyze_v2.py / analyze_v2_used.py, unless a history says otherwise.
Case ids are pair ids (C/X/SC/SX/R codes), never text.
"""
import csv, datetime, hashlib, json, os, subprocess, sys

EV = '/srv/hive-evidence'
EV_SW = EV + '/t-2026-12-14-wmtm-e07v3-live-switch'
EV_V2 = EV + '/t-2026-12-12-wmtm-m04-e07-v2/obs'
J_SEEDED = 'journal:924cdfb72fa4'      # sha256[:12] of the seeded replay journal (m04s_j_all.metta)
J_REAL = 'journal:stored-real'          # the stored real journal of the seeded task
J_S2 = 'journal:t-2026-12-02-wmtm-s2-interactions'
V2 = 'experiments/m04e07_v2/results/'
V3 = 'experiments/m04e07_v3/results/'
SD = 'experiments/m04e07_seeded/'

F_V1 = 'statement_corrections=True'
F_V2 = 'statement_corrections_v2=True'
F_V3 = 'statement_corrections_v3=True'
F_SUP = 'value_supersession=True'
F_M04 = 'contradiction_resolution=True'

REPO = None


def git(*a):
    return subprocess.run(['git', '-C', REPO] + list(a), capture_output=True, check=True).stdout


def read_bytes(src):
    if src.startswith('git:'):
        _, br, p = src.split(':', 2)
        return git('show', '%s:%s' % (br, p))
    path = src if src.startswith('/') else os.path.join(REPO, src)
    with open(path, 'rb') as f:
        return f.read()


_cache = {}


def load(src):
    if src not in _cache:
        b = read_bytes(src)
        _cache[src] = (json.loads(b), hashlib.sha256(b).hexdigest())
    return _cache[src]


def grp60(pid):
    return 'shaped' if pid.startswith('S') else 'natural'


def cr(p):
    return int(bool(p['ltm_new']) and not p['ltm_old'])


# loaders: each returns (dict case_id -> (case_group, outcome), number of cases whose runs disagree)
def L_analysis(d, arm):
    A = d['pairs'][arm]; out = {}; dis = 0
    for g in ('natural', 'shaped'):
        for pid, x in A[g + '.current_right']['by_pair'].items():
            out[pid] = (g, int(bool(x[0]))); dis += len(set(map(bool, x))) > 1
    return out, dis


def L_seeded_summary(d, arm):
    bp = d['pairs'][arm]['current_right']['by_pair']; out = {}; dis = 0
    for pid, x in bp.items():
        out[pid] = (grp60(pid), int(bool(x[0]))); dis += len(set(map(bool, x))) > 1
    return out, dis


def L_probes(d, keep=None, key=None):
    p = d[key]['probes'] if key else d['probes']
    return {pid: (grp60(pid), cr(x)) for pid, x in p.items() if keep is None or pid in keep}, 0


def L_real9(d, arm):
    out = {}; dis = 0
    for pid, A in d['per_pair'].items():
        x = [bool(r['current_right']) for r in A[arm]]
        out[pid] = ('real9', int(x[0])); dis += len(set(x)) > 1
    return out, dis


def L_real30(d, key):
    # per_pair code digits: ltm_old, ltm_new, block_old, block_new (REPORT.md rework 7; checked against the run totals)
    R = d[key]; pp = R['per_pair']
    for i, f in enumerate(('ltm_old', 'ltm_new', 'block_old', 'block_new')):
        if sum(int(c[i]) for c in pp.values()) != R[f]:
            raise SystemExit('real30 code order check failed for %s %s' % (key, f))
    return {pid: ('real30', int(c[1] == '1' and c[0] == '0')) for pid, c in pp.items()}, 0


def L_m04direct(d, setting):
    out = {}
    for pid, A in d['pairs'].items():
        x = A[setting]
        out[pid] = ('real22', int(x['neg_admitted'] == 0 or not x['resident_kept']))
    return out, 0


def D(code='none', groups=(), named=(), source=''):
    return {'code': code, 'scope_groups': list(groups), 'named_cases': list(named), 'source': source}


STATIC_V2 = ['C03', 'C06', 'C08', 'C09', 'C10', 'C15', 'C18', 'C23', 'C28', 'C30', 'C34', 'C35', 'C41', 'C52', 'C53',
             'SC03', 'SC06', 'SC08', 'SC09', 'SC10', 'SC15', 'SC18', 'SC19', 'SC23', 'SC26', 'SC30', 'SC34', 'SC35',
             'SC36', 'SC41', 'SC43', 'SC51', 'SC52', 'SC53']
STATIC_V2B = [x for x in STATIC_V2 if x != 'SC52']
ABL = ['C52', 'SC03', 'SC08', 'SC15', 'SC43', 'SC53']
CX = ['C03', 'C35', 'X03', 'X35']
CAN4 = {'C03', 'SC03', 'SX03', 'X03'}

d_v2 = D('touches_named', ('natural', 'shaped'), STATIC_V2, 'experiments/m04e07_v2/static_retire.json@84b0c64 (static retirement table, committed before results dc3786e)')
d_v2a = D('touches_some', ('shaped',), ['SC28', 'SX26'], '00a441c (review 1 finding 2); experiments/m04e07_v2/REPORT.md@7a309e7')
d_v2b = D('restores', ('shaped',), STATIC_V2B, '69b4f26; experiments/m04e07_v2/REPORT.md@d58b154 (static_retire_rw2 shaped 18)')
d_v3 = D('touches_named', ('natural', 'shaped'), ABL, 'experiments/m04e07_v2/REPORT.md@0681ba0; experiments/m04e07_v2/results/rw2_window_ablation.txt@f728b29')
d_dep = D('no_change', ('natural', 'shaped'), [], 'experiments/m04e07_v3/REPORT.md@5e17415 (switch plan canary pass line); ' + EV_SW + '/code/pick_map.txt')
d_eq = D('no_change', ('natural', 'shaped'), [], EV_SW + '/code/pick_map.txt; ' + EV_SW + '/equiv/run_equiv.sh')
d_cov = D('no_change', ('real30',), [], SD + 'rework7/real_coverage.json@4fddcf3')

H1, H2, H3, H4, H5, H6, H7, H8, H9, H10, H11 = ('e07-history', 'e07-both-flags-history', 'e07v2-arms', 'e07v3-arms',
    'm04e07v1-seeded-arms', 'e07v1-seeded-harness-reruns', 'e07-canary11', 'e07-backport-equiv-off',
    'm04e07v1-real9-arms', 'm04e07v1-real30-arms', 'm04-direct-real22')

# (history, feature, step, version, commit, flags, conversation, source, loader, loader args, declared, notes)
V = [
    (H1, 'E-07', 0, 'off', 'e72e3f3', '', J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('off',), D(), ''),
    (H1, 'E-07', 1, 'e07-v1', '27d54df', F_V1, J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('e07',), D(), 'replay_seeded_v2.py_rework8b;off_arm_identical_per_pair_to_v2_off'),
    (H1, 'E-07', 2, 'e07-v2', 'e72e3f3', F_V2, J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('e07v2',), d_v2, 'e3_history'),
    (H1, 'E-07', 3, 'e07-v2a', '00a441c', F_V2, J_SEEDED, V2 + 'rw1_analysis.json', L_analysis, ('e07v2',), d_v2a, 'e3_history;rw1_pair1_analysis_is_replicate'),
    (H1, 'E-07', 4, 'e07-v2b', '69b4f26', F_V2, J_SEEDED, V2 + 'rw2_analysis.json', L_analysis, ('e07v2',), d_v2b, 'e3_history;rw2_pair1_analysis_is_replicate'),
    (H1, 'E-07', 5, 'e07-v3', '0aaa0ad', F_V3, J_SEEDED, V3 + 'rw1_analysis.json', L_analysis, ('e07v3',), d_v3, 'e3_history'),
    (H1, 'E-07', 6, 'e07-v3-deploy', 'aad4b88', F_V3, J_SEEDED, EV_SW + '/canary/canary_analysis.json', L_analysis, ('e07v3',), d_dep, 'deploy_canary_backport_single_run;verdict_PASS'),
    (H2, 'E-07', 0, 'off', 'e72e3f3', '', J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('off',), D(), ''),
    (H2, 'E-07', 1, 'v2both', 'e72e3f3', F_V2 + ';' + F_SUP, J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('v2both',), D(), ''),
    (H2, 'E-07', 2, 'v2both-a', '00a441c', F_V2 + ';' + F_SUP, J_SEEDED, V2 + 'rw1_analysis.json', L_analysis, ('v2both',), d_v2a, ''),
    (H2, 'E-07', 3, 'v2both-b', '69b4f26', F_V2 + ';' + F_SUP, J_SEEDED, V2 + 'rw2_analysis.json', L_analysis, ('v2both',), D('restores', ('shaped',), [], d_v2b['source']), ''),
    (H2, 'E-07', 4, 'v3both-fit', 'c97ba1e', F_V3 + ';' + F_SUP, J_SEEDED, V3 + 'v3_analysis.json', L_analysis, ('v3both',), d_v3, 'commit_inferred_from_report_and_timing;single_run'),
    (H2, 'E-07', 5, 'v3both', '912f953', F_V3 + ';' + F_SUP, J_SEEDED, V3 + 'rw2_analysis.json', L_analysis, ('v3both',), D('no_change', ('natural', 'shaped'), [], 'experiments/m04e07_v3/REPORT.md@912f953 (confound caveat)'), 'code_equals_0aaa0ad_outside_experiments'),
    (H3, 'E-07', 0, 'off', 'e72e3f3', '', J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('off',), D(), ''),
    (H3, 'E-07', 1, 'e07v2', 'e72e3f3', F_V2, J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('e07v2',), d_v2, ''),
    (H3, 'M-04', 2, 'sup', 'e72e3f3', F_SUP, J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('sup',), D(), 'static_table_has_sup_rows_not_coded_as_declaration'),
    (H3, 'E-07', 3, 'v2both', 'e72e3f3', F_V2 + ';' + F_SUP, J_SEEDED, V2 + 'v2_analysis.json', L_analysis, ('v2both',), D(), ''),
    (H4, 'E-07', 0, 'off', '0aaa0ad', '', J_SEEDED, V3 + 'rw1_analysis.json', L_analysis, ('off',), D(), ''),
    (H4, 'E-07', 1, 'e07v3', '0aaa0ad', F_V3, J_SEEDED, V3 + 'rw1_analysis.json', L_analysis, ('e07v3',), d_v3, ''),
    (H4, 'E-07', 2, 'v3both', '912f953', F_V3 + ';' + F_SUP, J_SEEDED, V3 + 'rw2_analysis.json', L_analysis, ('v3both',), D('touches_named', ('natural',), CX, 'experiments/m04e07_v3/REPORT.md@912f953 (confound caveat)'), ''),
    (H5, 'M-04/E-07', 0, 'off', '27d54df', '', J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('off',), D(), ''),
    (H5, 'M-04', 1, 'm04', '27d54df', F_M04, J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('m04',), D(), ''),
    (H5, 'E-07', 2, 'e07', '27d54df', F_V1, J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('e07',), D(), ''),
    (H5, 'M-04/E-07', 3, 'both', '27d54df', F_V1 + ';' + F_M04, J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('both',), D(), ''),
    (H6, 'E-07', 0, 'e07-harness-v2', '27d54df', F_V1, J_SEEDED, SD + 'v2_summary.json', L_seeded_summary, ('e07',), D(), 'probe_worker_race;rework6_summary_is_reanalysis_replicate'),
    (H6, 'E-07', 1, 'e07-harness-v2r7', '27d54df', F_V1, J_SEEDED, SD + 'rework7/v2r7_probes.json', L_probes, (None, 'e07_1'), D(), 'run1_of_2;report_12_of_60_probe_flags_differ_between_runs'),
    (H6, 'E-07', 2, 'e07-harness-v2r8', '27d54df', F_V1, J_SEEDED, SD + 'rework8/v2r8_summary.json', L_seeded_summary, ('e07',), D(), 'declared_invalid_by_report_recall_skipped'),
    (H6, 'E-07', 3, 'e07-harness-v2r8b', '27d54df', F_V1, J_SEEDED, SD + 'rework8/v2r8b_summary.json', L_seeded_summary, ('e07',), D(), 'final_valid'),
    (H7, 'E-07', 0, 'off', '082d376', '', J_SEEDED, EV_V2 + '/pilot11_off.json', L_probes, (CAN4,), D(), 'commit_from_report_pre_series_rule'),
    (H7, 'E-07', 1, 'v2both-pre-series', '082d376', F_V2 + ';' + F_SUP, J_SEEDED, EV_V2 + '/pilot11_v2both.json', L_probes, (CAN4,), D(), 'commit_from_report_pre_series_rule'),
    (H7, 'E-07', 2, 'v2both-a', '00a441c', F_V2 + ';' + F_SUP, J_SEEDED, EV_V2 + '/rw1/pilot11_v2both_rw1.json', L_probes, (CAN4,), D(), 'report_measure_is_retirement_log'),
    (H7, 'E-07', 3, 'v3both-fit', 'c97ba1e', F_V3 + ';' + F_SUP, J_SEEDED, V3 + 'canary_v3both.probes.json', L_probes, (CAN4,), D(), 'C35_X35_probed_only_here_dropped'),
    (H8, 'E-07', 0, 'off-live', 'd24220e', '', J_S2, EV_SW + '/equiv/eq_d24220e_off.json', L_probes, (), D(), 'replicate_eq_d24220e_rep_off_same_probes_hash'),
    (H8, 'E-07', 1, 'off-backport', 'aad4b88', '', J_S2, EV_SW + '/equiv/eq_backport_off.json', L_probes, (), d_eq, ''),
    (H8, 'E-07', 2, 'off_r-live', 'd24220e', 'reasoner=pettachainer', J_S2, EV_SW + '/equiv/eq_d24220e_off_r.json', L_probes, (), D(), ''),
    (H8, 'E-07', 3, 'off_r-backport', 'aad4b88', 'reasoner=pettachainer', J_S2, EV_SW + '/equiv/eq_backport_off_r.json', L_probes, (), d_eq, 'compare_off_r_DIFFERENT_on_raw_fields'),
    (H9, 'M-04/E-07', 0, 'off', '27d54df', '', J_REAL, SD + 'real/real_summary.json', L_real9, ('off',), D(), ''),
    (H9, 'M-04', 1, 'm04', '27d54df', F_M04, J_REAL, SD + 'real/real_summary.json', L_real9, ('m04',), D(), ''),
    (H9, 'E-07', 2, 'e07', '27d54df', F_V1, J_REAL, SD + 'real/real_summary.json', L_real9, ('e07',), D(), ''),
    (H9, 'M-04/E-07', 3, 'both', '27d54df', F_V1 + ';' + F_M04, J_REAL, SD + 'real/real_summary.json', L_real9, ('both',), D(), ''),
    (H10, 'M-04/E-07', 0, 'off', '27d54df', '', J_REAL, SD + 'rework7/real7_summary.json', L_real30, ('off_1',), D(), 'run2_identical_totals'),
    (H10, 'M-04', 1, 'm04', '27d54df', F_M04, J_REAL, SD + 'rework7/real7_summary.json', L_real30, ('m04_1',), d_cov, ''),
    (H10, 'E-07', 2, 'e07', '27d54df', F_V1, J_REAL, SD + 'rework7/real7_summary.json', L_real30, ('e07_1',), d_cov, ''),
    (H10, 'M-04/E-07', 3, 'both', '27d54df', F_V1 + ';' + F_M04, J_REAL, SD + 'rework7/real7_summary.json', L_real30, ('both_1',), d_cov, ''),
    (H11, 'M-04', 0, 'off-c0.5', '27d54df', '', J_REAL, SD + 'rework8/m04_direct_r8.json', L_m04direct, ('off_c0.5',), D(), 'outcome_is_resolution_not_correctness'),
    (H11, 'M-04', 1, 'on-c0.5', '27d54df', F_M04, J_REAL, SD + 'rework8/m04_direct_r8.json', L_m04direct, ('on_c0.5',), D(), ''),
    (H11, 'M-04', 2, 'off-c0.95', '27d54df', 'candidate_confidence=0.95', J_REAL, SD + 'rework8/m04_direct_r8.json', L_m04direct, ('off_c0.95',), D(), 'confidence_is_harness_param'),
    (H11, 'M-04', 3, 'on-c0.95', '27d54df', F_M04 + ';candidate_confidence=0.95', J_REAL, SD + 'rework8/m04_direct_r8.json', L_m04direct, ('on_c0.95',), D(), ''),
]

M_AN = 'natural.current_right,shaped.current_right by_pair[run 0] (pairs[<arm>] in *_analysis.json)'
HIST = {
    H1: dict(task_ids=['t-2026-12-02-wmtm-m04-e07-contradictions', 't-2026-12-10-wmtm-m04-e07-seeded', 't-2026-12-12-wmtm-m04-e07-v2', 't-2026-12-12-wmtm-e07-v3', 't-2026-12-14-wmtm-e07v3-live-switch'],
             feature='E-07', measure=M_AN + '; current_right by_pair[run 0] in v2r8b_summary.json for e07-v1', case_set='seeded60',
             contract={'group': 'shaped', 'pass_line_k': 18, 'of_n': 30,
                       'source': 'experiments/m04e07_v3/REPORT.md@5e17415 (switch plan; squashed into ed96bb9/8dc45a3); ' + EV_SW + '/tools/chain_canary_deploy.sh line 61',
                       'applies_to_version': 'e07-v3-deploy', 'written_after_version': 'e07-v3',
                       'also': [{'group': 'natural', 'pass_line_k': 15, 'of_n': 30}], 'extra_condition_codes': ['old_proved==0', 'FR-A==0']},
             notes='steps2-5_equal_e3_history;pass_line_equals_v3_score_no_margin;deploy_canary_PASS;v1_from_other_replay_script_same_parsed_input'),
    H2: dict(task_ids=['t-2026-12-12-wmtm-m04-e07-v2', 't-2026-12-12-wmtm-e07-v3'], feature='E-07', measure=M_AN, case_set='seeded60', contract=None,
             notes='flag_name_changes_v2_to_v3;v3both-fit_used_cue_shapes_fitted_on_heldout'),
    H3: dict(task_ids=['t-2026-12-12-wmtm-m04-e07-v2'], feature='M-04/E-07', measure=M_AN, case_set='seeded60', contract=None, notes='settings_same_commit'),
    H4: dict(task_ids=['t-2026-12-12-wmtm-e07-v3'], feature='E-07', measure=M_AN, case_set='seeded60', contract=None, notes='settings_same_code'),
    H5: dict(task_ids=['t-2026-12-10-wmtm-m04-e07-seeded'], feature='M-04/E-07', measure='current_right by_pair[run 0] in v2r8b_summary.json', case_set='seeded60', contract=None, notes='m04_equals_off;both_equals_e07;runs_agree'),
    H6: dict(task_ids=['t-2026-12-10-wmtm-m04-e07-seeded'], feature='E-07', measure='current_right by_pair[run 0]; v2r7 computed from probes as ltm_new and not ltm_old', case_set='seeded60', contract=None,
             notes='versions_differ_in_replay_harness_only_not_wmtm_code;v1_superseded_runs_not_kept;measurement_noise_history'),
    H7: dict(task_ids=['t-2026-12-12-wmtm-m04-e07-v2', 't-2026-12-12-wmtm-e07-v3'], feature='E-07', measure='current_right computed from probes (ltm_new and not ltm_old); reports used retirement-log pass/fail per designed pair',
             case_set='canary11-4probes', contract=None, notes='off_v3_canary_c97ba1e_is_replicate_all_zero;11_turns_same_seed_set'),
    H8: dict(task_ids=['t-2026-12-14-wmtm-e07v3-live-switch'], feature='E-07', measure='current_right computed from probes; report measure is probe-hash equality', case_set='s2-first20turns-60probes', contract=None,
             notes='all_outcomes_zero_at_20_turns;uninformative_for_right_wrong'),
    H9: dict(task_ids=['t-2026-12-10-wmtm-m04-e07-seeded'], feature='M-04/E-07', measure='current_right per_pair[arm][run 0] in real_summary.json', case_set='real9', contract=None, notes='all_arms_all_zero;nothing_fired'),
    H10: dict(task_ids=['t-2026-12-10-wmtm-m04-e07-seeded'], feature='M-04/E-07', measure='current_right from per_pair bit string (ltm_old,ltm_new,block_old,block_new; ltm_new=1 and ltm_old=0) in real7_summary.json', case_set='real30', contract=None,
              notes='all_arms_identical;ids_X00-X21_are_real_located_pairs_not_seeded_X'),
    H11: dict(task_ids=['t-2026-12-10-wmtm-m04-e07-seeded'], feature='M-04', measure='resolved = neg_admitted==0 or resident evicted (extractor-defined from m04_direct_r8.json fields)', case_set='real22', contract=None,
              notes='mechanism_test_not_correctness;canary_in_same_file_not_a_case'),
}


def rows():
    out = []
    for h, feat, step, ver, commit, flags, conv, src, fn, args, decl, note in V:
        d, sha = load(src)
        cases, dis = fn(d, *args)
        out.append(((h, feat, step, ver, commit, flags, conv, src, sha, decl, note, dis), cases))
    return out


def date_commit(c):
    try:
        return git('show', '-s', '--format=%cI', c).decode().strip()
    except Exception:
        return ''


def date_added(src):
    if src.startswith('/'):
        return ''
    p = src.split(':', 2)[2] if src.startswith('git:') else src
    try:
        o = git('log', '--all', '--diff-filter=A', '--format=%cI', '--', p).decode().split()
        return o[-1] if o else ''
    except Exception:
        return ''


def main():
    global REPO
    if len(sys.argv) < 2: sys.exit(__doc__)
    REPO = sys.argv[1]
    R = rows()
    if '--json' in sys.argv:
        H = {}
        for (h, feat, step, ver, commit, flags, conv, src, sha, decl, note, dis), cases in R:
            m = HIST[h]
            e = H.setdefault(h, {'history': h, 'feature': m['feature'], 'task_ids': m['task_ids'], 'outcome_measure': m['measure'],
                                 'case_set': {'code': m['case_set'], 'n_cases': len(cases), 'n_conversations': 1},
                                 'versions': [], 'contract': m['contract'], 'rerun': None, 'notes_code': m['notes']})
            g = {}
            for pid, (cg, o) in cases.items():
                g.setdefault(cg, [0, 0]); g[cg][0] += o; g[cg][1] += 1
            mt = datetime.datetime.fromtimestamp(os.path.getmtime(src)).astimezone().isoformat(timespec='seconds') if src.startswith('/') else ''
            e['versions'].append({'step': step, 'version': ver, 'commit': commit, 'commit_date_iso': date_commit(commit) if commit else '',
                                  'result_date_iso': date_added(src), 'result_file_mtime_iso': mt,
                                  'flags': flags, 'declared': decl, 'granularity': 'per_case', 'source': src, 'source_sha256': sha,
                                  'k_by_group': {k: v[0] for k, v in sorted(g.items())}, 'n_by_group': {k: v[1] for k, v in sorted(g.items())},
                                  'runs_disagreeing_cases': dis, 'notes_code': note})
        json.dump(list(H.values()), sys.stdout, indent=1); print(); return
    w = csv.writer(sys.stdout, lineterminator='\n')
    w.writerow(['history', 'feature', 'step', 'version', 'commit', 'flags', 'case_group', 'case_id', 'conversation', 'outcome', 'k', 'n', 'granularity', 'source', 'source_sha256'])
    for (h, feat, step, ver, commit, flags, conv, src, sha, decl, note, dis), cases in R:
        for pid in sorted(cases):
            cg, o = cases[pid]
            w.writerow([h, feat, step, ver, commit, flags, cg, pid, conv, o, o, 1, 'per_case', src, sha])


if __name__ == '__main__':
    main()
