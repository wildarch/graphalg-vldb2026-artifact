#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import shutil
import subprocess

def load_json(conn, json_path):
    nodes_path = json_path / 'nodes.jsonl.gz'
    print(f"Loading {nodes_path}")
    conn.execute(f"""
        CREATE TABLE nodes AS (
            SELECT
                json.node.id::VARCHAR as id,
                (json.node.labels[0]::VARCHAR)[2:-2] AS label
            FROM read_json_objects('{nodes_path}')
        )
    """)

    rels_path = json_path / 'rels.jsonl.gz'
    print(f"Loading {rels_path}")
    conn.execute(f"""
        CREATE TABLE rels AS (
            SELECT
                json.rel.start::INT64 as source,
                json.rel.end::INT64 as target,
                json.rel.type[2:-2] AS type,
                json.rel.properties.rank::INT64 as rank
            FROM read_json_objects('{rels_path}')
        )
    """)

    conn.execute("""
        CREATE TABLE CITES AS (
            SELECT
                source,
                target,
                EXISTS(
                    FROM rels con1, rels con2
                    WHERE con1.type = 'HAS_CONTRIBUTED_TO'
                        AND con2.type = 'HAS_CONTRIBUTED_TO'
                        AND cites.source = con1.target
                        AND cites.target = con2.target
                        AND con1.source = con2.source
                        AND (con1.rank = 1 AND con2.rank = 1)
                ) AS is_self_ref,
            FROM rels cites
            WHERE cites.type = 'CITES'
        )
    """)

    conn.execute("""
        CREATE TABLE Product AS (
            SELECT id
            FROM nodes
            WHERE label = 'Product'
        )
    """)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('dbfile', type=Path)
    parser.add_argument('json_path', type=Path)
    args = parser.parse_args()

    conn = duckdb.connect(args.dbfile)
    load_json(conn, args.json_path)
