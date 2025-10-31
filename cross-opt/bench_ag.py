#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import subprocess
import re

def run(graph_dir, query_path, avantgraph_bin):
    result = subprocess.run([
        avantgraph_bin,
        graph_dir,
        query_path,
        '--output-path=/dev/null',
        '--print-execution-time',
    ], capture_output=True, text=True)

    start_match = re.search(r'Processing starts at (\d+)', result.stdout)
    end_match = re.search(r'Processing ends at (\d+)', result.stdout)

    if start_match and end_match:
        start_time = int(start_match.group(1))
        end_time = int(end_match.group(1))
        return end_time - start_time
    else:
        raise ValueError("Could not parse start and end times from avantgraph output")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('graph_dir', type=Path)
    parser.add_argument('--avantgraph', type=Path, default="build-release/src/tools/avantgraph/avantgraph")
    parser.add_argument('--stats', type=Path, default="/tmp/stats.duckdb")
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--min-iters', type=int, default=1)
    parser.add_argument('--max-iters', type=int, default=50)
    args = parser.parse_args()

    query_dir = Path(__file__).parent
    cases = {
        'baseline': query_dir / 'pr-skg.ipr',
        'aggregate': query_dir / 'pr-skg-agg.ipr',
        'filter': query_dir / 'pr-skg-filter.ipr',
    }

    stats_conn = duckdb.connect(args.stats)
    stats_conn.execute("""
        CREATE TABLE IF NOT EXISTS stats(
            platform VARCHAR,
            layers INT,
            view_type VARCHAR,
            millis INT
        )
    """)

    # Delete results from earlier runs
    stats_conn.execute("DELETE FROM stats WHERE platform = 'ag'")

    for iters in range(args.min_iters, args.max_iters + 1):
        print(f"Iters: {iters}")
        for case in cases:
            with open(cases[case], 'r') as template_file:
                tmpl = template_file.read()
            query = tmpl.replace('ITERS', str(iters))
            query_path = Path('/tmp/cross-opt.ipr')
            with open(query_path, 'w') as query_file:
                query_file.write(query)

            for trial in range(args.trials):
                millis = run(args.graph_dir, query_path, args.avantgraph)
                print(f"Ran case {case} in {millis}ms")
                stats_conn.execute(
                    "INSERT INTO stats VALUES (?, ?, ?, ?)",
                    ['ag', iters, case, millis])
