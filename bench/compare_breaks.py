"""Compare two complete physical FAN1 station runs. No serial access or switching."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from bench_core import read_csv, require
from review import check_run


def physical_run(folder, scenario):
    require(scenario in ('left', 'both', 'stop'), 'Unknown FAN1 comparison condition')
    meta = json.loads((folder / 'result.json').read_text(encoding='utf8'))
    require(meta.get('source') == 'USB' and meta.get('trial') == scenario,
            'Expected a USB ' + scenario + ' trial, without replay or simulation')
    status, result = check_run(folder)
    require(status == 'MATCH' and result['review'] == 'Expected pattern',
            'Trial incomplete, inconsistent or outside the intended scenario')
    start, end = (datetime.fromisoformat(result[key]) for key in ('started', 'ended'))
    require(abs((end-start).total_seconds()-960) <= 3, 'Check actual run duration')
    records = (folder / 'serial.txt').read_text(encoding='utf8').splitlines()
    stamps, actions = [], []
    for line in records:
        stamp, _, body = line.partition(' ')
        if body.startswith('OPERATOR DONE '):
            actions.append((len(stamps),body))
        else:
            require(body.startswith(('K,','KAAN,')), 'Unexpected serial record')
            stamps.append(datetime.fromisoformat(stamp))
    require(len(stamps)==960 and all(abs((s-start).total_seconds()-i) < 3
            for i,s in enumerate(stamps,1)), 'Check sample timing')
    expected = [] if scenario!='both' else [
        (result['done_sec'], f"OPERATOR DONE {result['done_sec']}s {result['operator']}")]
    require(actions == expected, 'Check the acknowledgement log')
    if scenario!='both':
        require(result['done_sec'] is None and result['estimate_Wh']==0 and not result['bench_only_rows'],
                'Unexpected acknowledgement or credit in control')
    watts = read_csv(folder / 'readings.csv')
    return start, end, result, watts


def compare(control, action):
    cs, ce, c, cw = physical_run(control,'left')
    ts, te, t, tw = physical_run(action,'both')
    require(ce <= ts or te <= cs, 'Overlapping trials')
    require(c['rated_W'] == t['rated_W'], 'Different fan ratings')
    require(c['estimate_Wh'] == 0, 'Review control credit')
    diff = (sum(cw[:900])-sum(tw[:900]))/3600
    return dict(control_Wh=c['break_Wh'], action_Wh=t['break_Wh'],
                observed_difference_Wh=round(diff,9),
                gateway_estimate_Wh=t['estimate_Wh'],
                estimate_minus_difference_Wh=round(t['estimate_Wh']-diff,9),
                first_four_minutes_mean_W=[round(sum(w[:240])/240,6) for w in (cw,tw)],
                scope='Same-sensor comparison over 900 s. Check matching loads and conditions independently. No calibration or causal guarantee.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('left_running',type=Path)
    parser.add_argument('done_and_stop',type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.left_running,args.done_and_stop),indent=2))
