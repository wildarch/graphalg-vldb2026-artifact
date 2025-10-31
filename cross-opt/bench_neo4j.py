#!/usr/bin/env python3
from neo4j import GraphDatabase, Result
from pathlib import Path
import argparse
import duckdb
import neo4j
import re
import subprocess
import time

LOAD_BASELINE = """
    CALL gds.graph.project('pr-graph', 'Vertex', 'EDGE')
"""

LOAD_AGGREGATE = """
    MATCH (source:Vertex)-[:EDGE]->(target:Vertex)
    WITH DISTINCT source, target
    WITH gds.graph.project('pr-graph', source, target) as g
    RETURN g.graphName
"""

LOAD_FILTER = """
    MATCH (source:Vertex)-[r:EDGE]->(target:Vertex)
    WHERE NOT r.is_self_ref
    WITH gds.graph.project('pr-graph', source, target) as g
    RETURN g.graphName
"""

LOAD_CASES = {
    'baseline': LOAD_BASELINE,
    'aggregate': LOAD_AGGREGATE,
    'filter': LOAD_FILTER,
}

DROP = "CALL gds.graph.drop('pr-graph', false) YIELD graphName"

def now_millis():
    return time.time_ns() // 1_000_000

def run(driver, iters, case):
    start_millis = now_millis()

    # NOTE: Benchmarking everything, including graph loading and dropping.
    driver.execute_query(LOAD_CASES[case])
    driver.execute_query(f"""
        CALL graphalytics.pregel.pr.write('pr-graph', {{
            maxIterations:{iters},
            dampingFactor:0.85
        }})
        YIELD ranIterations
    """)
    driver.execute_query(DROP)

    end_millis = now_millis()

    return end_millis - start_millis

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--stats', type=Path, default="/tmp/stats.duckdb")
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--min-iters', type=int, default=1)
    parser.add_argument('--max-iters', type=int, default=50)
    args = parser.parse_args()

    driver = GraphDatabase.driver("bolt://localhost:7687")
    # Drop any left-over projected graphs.
    driver.execute_query(DROP)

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
    stats_conn.execute("DELETE FROM stats WHERE platform = 'neo4j'")

    for iters in range(args.min_iters, args.max_iters + 1):
        print(f"Iters: {iters}")
        for case in LOAD_CASES:
            for trial in range(args.trials):
                millis = run(driver, iters, case)
                print(f"Ran case {case} in {millis}ms")
                stats_conn.execute(
                    "INSERT INTO stats VALUES (?, ?, ?, ?)",
                    ['neo4j', iters, case, millis])
