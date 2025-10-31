#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import subprocess

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('dbfile', type=Path)
    parser.add_argument('neo4j_root', type=Path)
    args = parser.parse_args()

    neo4j_admin = args.neo4j_root / 'bin' / 'neo4j-admin'

    conn = duckdb.connect(args.dbfile)

    nodes_path = Path('/tmp/nodes.csv')
    conn.execute(f"""
        COPY (
            SELECT
                id as "vertexId:ID(Vertex)",
            FROM Product
        ) TO '{nodes_path}' (HEADER)
    """)

    edges_path = Path('/tmp/edges.csv')
    conn.execute(f"""
        COPY (
            SELECT
                source AS ":START_ID(Vertex)",
                target AS ":END_ID(Vertex)",
                is_self_ref AS "is_self_ref:BOOLEAN",
            FROM CITES
        ) TO '{edges_path}' (HEADER)
    """)

    subprocess.run([
        neo4j_admin,
        "database",
        "import",
        "full",
        "graphalytics",
        "--overwrite-destination=true",
        "--id-type=INTEGER",
        "--nodes=Vertex=" + str(nodes_path),
        "--relationships=EDGE=" + str(edges_path),
    ])
