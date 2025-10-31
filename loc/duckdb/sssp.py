import duckdb
def run(graph, start, out):
    conn = duckdb.connect()
    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")
    conn.execute(f"""
        CREATE TABLE d AS SELECT {start} as id, CAST(0 AS DOUBLE) AS dist
    """)
    while True:
        conn.execute("""
            CREATE TABLE d2 AS
            SELECT id, min(dist) AS dist
            FROM (
                SELECT g.e.target AS id, d.dist + e.weight AS dist
                FROM d
                JOIN g.e ON d.id = e.source
                UNION ALL
                SELECT id, dist
                FROM d
            )
            GROUP BY id
        """)
        (diff,) = conn.sql("""
            SELECT count(id) AS numChanged FROM (
                (
                    SELECT id, dist FROM d
                    EXCEPT
                    SELECT id, dist FROM d2
                ) UNION ALL (
                    SELECT id, dist FROM d2
                    EXCEPT
                    SELECT id, dist FROM d
                )
            )
        """).fetchone()
        conn.execute("DROP TABLE d")
        conn.execute("ALTER TABLE d2 RENAME TO d")
        if diff == 0:
            break

    conn.execute("""
        CREATE TABLE sssp AS
        SELECT v.id, coalesce(cast(d.dist AS text), 'infinity') AS dist
        FROM g.v
        LEFT JOIN d ON d.id = v.id
    """)
    conn.execute(f"COPY (SELECT * FROM sssp ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)")