"""Verify recovered aggregates offline using unchanged notebook calculation cells.

Never executes part1, pip magics, yfinance cells, or plotting cells. Copies inputs
to a temporary directory so the original part2 CSV write cannot alter recovery.
"""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import shutil

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def deny_network(*args, **kwargs):
    raise RuntimeError('Network access is disabled during verification')


def notebook(part):
    return json.loads((ROOT / 'notebooks' / f'part{part}.ipynb').read_text(encoding='utf-8'))


def source(n, index):
    return ''.join(n['cells'][index]['source'])


def output(n, index):
    return ''.join(''.join(o.get('text', [])) or ''.join(o.get('data', {}).get('text/plain', []))
                   for o in n['cells'][index].get('outputs', []))


def relative_saved(text, label):
    section = text.split(f'=== Relative metrics vs {label} ===')[1].split('===')[0]
    return {line.split(':', 1)[0].strip(): float(line.split(':', 1)[1])
            for line in section.splitlines() if ':' in line}


def compare_relative(actual, saved):
    fields = {'n_obs': 'n_obs', 'alpha_daily': 'Alpha (mean daily excess)',
              'alpha_cum': 'Alpha (cumulative excess)', 'beta': 'Beta',
              'info_ratio_daily': 'Information Ratio (daily)'}
    for key, label in fields.items():
        np.testing.assert_allclose(actual[key], saved[label], rtol=1e-10, atol=1e-12)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, required=True,
                        help='Authorized local recovered CSV directory (not distributed)')
    parser.add_argument('--report', type=Path, help='Optional aggregate JSON report path')
    args = parser.parse_args()
    inputs = ['prices.csv', 'sentiment_scores.csv', 'prices_with_sentiment_and_position.csv']
    data_dir = args.data_dir.resolve()
    for name in inputs:
        if not (data_dir / name).is_file():
            parser.error(f'Missing required local input: {name}')
    socket.socket.connect = deny_network
    socket.socket.connect_ex = deny_network
    socket.create_connection = deny_network
    n2, n3 = notebook(2), notebook(3)
    captured = io.StringIO()
    ns = {'pd': pd, 'np': np}
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='htm-offline-') as temp:
        for name in inputs:
            shutil.copy2(data_dir / name, Path(temp) / name)
        try:
            os.chdir(temp)
            with contextlib.redirect_stdout(captured):
                for i in [4, 6, 9, 11, 12, 15]:
                    exec(compile(source(n2, i), f'part2-cell-{i}', 'exec'), ns)
                # Compare generated baseline features/positions with the recovered CSV.
                recovered = pd.read_csv(data_dir / inputs[2], parse_dates=['date'])
                generated = pd.read_csv(inputs[2], parse_dates=['date'])
                pd.testing.assert_frame_equal(generated, recovered, check_exact=False,
                                              rtol=1e-10, atol=1e-12)
                assert output(n2, 12).strip() in captured.getvalue()
                baseline = {k: float(ns[k]) for k in ['total_return', 'volatility', 'sharpe_ratio', 'max_drawdown']}
                baseline['n_days'] = len(ns['port'])
                baseline['annualization_frequency'] = float(ns['freq'])
                benchmark_return = float(ns['bh']['bh_equity'].iloc[-1] - 1)
                function = next(node for node in ast.parse(source(n2, 20)).body if isinstance(node, ast.FunctionDef))
                exec(compile(ast.Module(body=[function], type_ignores=[]), 'original-relative-metrics', 'exec'), ns)
                base_bh = ns['relative_metrics'](ns['port'], ns['bh'], 'port_ret', 'bh_ret', 'Equal-Weight Buy & Hold')
                compare_relative(base_bh, relative_saved(output(n2, 20), 'Equal-Weight Buy & Hold'))
                # Reuse the original optimization cells, including the unchanged grid.
                for i in [1, 2, 3, 5]:
                    exec(compile(source(n3, i), f'part3-cell-{i}', 'exec'), ns)
                saved_grid = output(n3, 3)
                dict_start = saved_grid.index("{'span'")
                saved_best = ast.literal_eval('(' + saved_grid[dict_start:].strip())
                for actual, saved in zip([ns['best_sharpe_row'], ns['best_return_row']], saved_best):
                    for key in saved:
                        np.testing.assert_allclose(actual[key], saved[key], rtol=1e-10, atol=1e-12)
                # All ten stored grid rows, at their original six-decimal precision.
                saved_rows = []
                for line in saved_grid[:dict_start].splitlines()[1:]:
                    parts = line.strip().rstrip(',').split()
                    if len(parts) == 5 and parts[0].isdigit():
                        saved_rows.append([float(x) for x in parts])
                assert len(saved_rows) == 10
                for expected, (idx, row) in zip(saved_rows, ns['res'].sort_values('sharpe', ascending=False).head(10).iterrows()):
                    np.testing.assert_allclose([idx, row['span'], row['threshold'], row['total_return'], row['sharpe']], expected, rtol=0, atol=5e-7)
                saved_optimal = ast.literal_eval(output(n3, 5))
                for key, value in saved_optimal.items():
                    np.testing.assert_allclose(ns['metrics_optimal'][key], value, rtol=1e-10, atol=1e-12)
                optimal_port = ns['port'].rename('port_ret').reset_index()
                optimal_bh = ns['relative_metrics'](optimal_port, ns['bh'], 'port_ret', 'bh_ret', 'Equal-Weight Buy & Hold')
                compare_relative(optimal_bh, relative_saved(output(n3, 9), 'Equal-Weight Buy & Hold'))
        finally:
            os.chdir(cwd)
    report = {
        'status': 'PASS',
        'scope': 'Recovered inputs and original calculation cells; no API calls or downloads.',
        'environment': {'python': __import__('platform').python_version(), 'pandas': pd.__version__, 'numpy': np.__version__},
        'input_sha256': {name: hashlib.sha256((data_dir / name).read_bytes()).hexdigest() for name in inputs},
        'checks': ['Baseline feature CSV matches recovery', 'Baseline four metrics match saved printed precision',
                   'All 42 grid combinations recomputed; ten saved leading rows match',
                   'Best Sharpe and best return dictionaries match', 'Six optimal absolute metrics match',
                   'Baseline and optimized same-universe relative metrics match'],
        'baseline': baseline,
        'best_sharpe': ns['best_sharpe_row'],
        'best_return': ns['best_return_row'],
        'optimal_metrics': ns['metrics_optimal'],
        'equal_weight_daily_rebalanced_return': benchmark_return,
        'baseline_relative_same_universe': base_bh,
        'optimal_relative_same_universe': optimal_bh,
        'not_recomputed': ['Gemini sentiment generation', 'SPY metrics and SPY curves: full historical SPY series not recovered',
                           'Original figure pixels preserved, not regenerated; complete grid had no saved numeric table'],
    }
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
