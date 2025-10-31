import duckdb
def run(graph, out):
    conn = duckdb.connect()
    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")
    conn.execute("""
        CREATE TABLE wcc AS
        SELECT id, id as prev, id as curr
        FROM g.v
    """)
    while True:
        conn.execute("""
                CREATE TABLE wcc_next AS
                SELECT
                    self.id,
                    any_value(self.curr) AS prev,
                    coalesce(MIN(neighbour.curr), any_value(self.curr)) AS curr
                FROM wcc self
                LEFT JOIN g.u ON (self.id = g.u.source)
                LEFT JOIN wcc neighbour ON (g.u.target = neighbour.id
                                            AND neighbour.curr < self.curr)
                GROUP BY self.id
        """)
        conn.execute("DROP TABLE wcc")
        conn.execute("ALTER TABLE wcc_next RENAME TO wcc")
        (diff,) = conn.sql("""
            SELECT COUNT(*) FROM wcc WHERE curr != prev
        """).fetchone()
        if diff == 0:
            break

    conn.execute(f"COPY (SELECT id, curr FROM wcc ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)")