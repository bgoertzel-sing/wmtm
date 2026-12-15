"""Recompute parse calls per arm from committed inputs only (results/rw5/parse_recompute_inputs.json):
window = [first turn start, last turn start + last turn duration]; count parse_log rows with ts in window."""
import json
I=json.load(open('results/rw5/parse_recompute_inputs.json'))
for a,v in I.items():
    s=v['turn_t0'][0]; e=v['turn_t0'][-1]+v['turn_t_s'][-1]
    print(a,'calls_in_window',sum(1 for t in v['parse_log_ts'] if s<=t<=e),'rows_after_first_turn',sum(1 for t in v['parse_log_ts'] if t>=s),'last_row_gap_s',round(s-max(v['parse_log_ts']),1))
