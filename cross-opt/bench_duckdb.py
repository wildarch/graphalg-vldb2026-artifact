#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import time

def now_millis():
    return time.time_ns() // 1_000_000

def run(graph, iterations, damping, vertices_view, edges_view, out=None, profile=False):
    conn = duckdb.connect()

    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")

    if profile:
        conn.execute("PRAGMA enable_profiling='json'")

    start_millis = now_millis()

    (prN,) = conn.sql("SELECT COUNT(*) FROM g.Product").fetchone()
    teleport = (1 - damping) / prN
    redistFactor = damping / prN

    vertices = conn.sql(vertices_view)
    edges = conn.sql(edges_view)

    conn.execute("""
        CREATE TABLE dangling AS
        SELECT id
        FROM vertices
        ANTI JOIN edges ON (source = id)
    """)

    conn.execute("""
        CREATE TABLE out_degree AS
        SELECT source AS  id, COUNT(*) AS degree
        FROM edges
        GROUP BY source
    """)

    conn.execute(f"""
        CREATE TABLE PR0 AS
        SELECT id, CAST(1.0/{prN} AS DOUBLE) AS value
        FROM vertices
    """)

    for i in range(1, iterations+1):
        (redist,) = conn.sql(f"""
            SELECT coalesce($redistFactor * SUM(pr{i-1}.value), 0)
            FROM dangling
            JOIN PR{i-1} USING (id)
        """, params={
            "redistFactor": redistFactor,
        }).fetchone()

        conn.execute(f"""
            CREATE TABLE PR{i} AS
            SELECT
                vertices.id AS id,
                  ($teleport + ($damping * SUM(coalesce(pr{i-1}.value / out_degree.degree, 0))) + $redist) AS value
            FROM vertices
            LEFT JOIN edges ON (target = vertices.id)
            LEFT JOIN pr{i-1} ON (pr{i-1}.id = source)
            LEFT JOIN out_degree ON (pr{i-1}.id = out_degree.id)
            GROUP BY vertices.id
        """, {
            "teleport": teleport,
            "damping": damping,
            "redist": redist,
        })

        conn.execute(f"DROP TABLE pr{i-1}")

    end_millis = now_millis()

    if out:
        conn.execute(f"COPY (SELECT * FROM pr{iterations} ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)")

    return end_millis - start_millis

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('dbfile', type=Path)
    parser.add_argument('--stats', type=Path, default="/tmp/stats.duckdb")
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--min-iters', type=int, default=1)
    parser.add_argument('--max-iters', type=int, default=50)
    args = parser.parse_args()

    VERTICES = "SELECT * FROM g.Product"

    BASELINE = "SELECT * FROM g.CITES"

    EDGES_AGGREGATE = """
        SELECT DISTINCT source, target
        FROM g.CITES
    """

    EDGES_FILTER = """
        SELECT source, target
        FROM g.CITES
        WHERE NOT g.CITES.is_self_ref
    """

    cases = {
        'baseline': BASELINE,
        'aggregate': EDGES_AGGREGATE,
        'filter': EDGES_FILTER,
    }

    stats_conn = duckdb.connect(args.stats)
    stats_conn.execute("""
        CREATE TABLE IF NOT EXISTS stats(
            platform VARCHAR,
            iterations INT,
            view_type VARCHAR,
            millis INT
        )
    """)

    # Delete results from earlier runs
    stats_conn.execute("DELETE FROM stats WHERE platform = 'duckdb'")

    for iters in range(args.min_iters, args.max_iters + 1):
        print(f"Iters: {iters}")
        for case in cases:
            for trial in range(args.trials):
                millis = run(args.dbfile, iters, 0.85, VERTICES, cases[case])
                print(f"Ran case {case} in {millis}ms")
                stats_conn.execute(
                    "INSERT INTO stats VALUES (?, ?, ?, ?)",
                    ['duckdb', iters, case, millis])
