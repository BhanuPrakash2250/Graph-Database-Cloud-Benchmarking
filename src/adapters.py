import os
import time

import redis
from arango import ArangoClient

from .neo4j_adapter import from_env


# ============================================================
# CognoDB
# ============================================================

def cognodb():
    return from_env("COGNODB", "cognodb", "cognodb")


# ============================================================
# Neo4j
# ============================================================

def neo4j():
    return from_env("NEO4J", "neo4j", "neo4j")


# ============================================================
# Memgraph
# ============================================================

def memgraph():
    from neo4j import GraphDatabase

    class MemgraphAdapter:
        name = "memgraph"

        def __init__(self):
            host = os.environ["MEMGRAPH_HOST"]
            port = os.getenv("MEMGRAPH_PORT", "7687")
            user = os.environ["MEMGRAPH_USER"]
            password = os.environ["MEMGRAPH_PASSWORD"]

            self.driver = GraphDatabase.driver(
                f"bolt+ssc://{host}:{port}",
                auth=(user, password)
            )

            self.driver.verify_connectivity()

        def close(self):
            self.driver.close()

        def run(self, query, **params):
            with self.driver.session() as session:
                return session.run(
                    query,
                    **params
                ).consume()

        def reset(self):
            self.run("MATCH (n) DETACH DELETE n")

        def indexes(self):
            queries = [
                "CREATE INDEX user_id_idx IF NOT EXISTS "
                "FOR (u:User) ON (u.id)",

                "CREATE INDEX user_group_idx IF NOT EXISTS "
                "FOR (u:User) ON (u.group)"
            ]

            for query in queries:
                try:
                    self.run(query)
                except Exception:
                    pass

        def load(self, edges):
            ids = sorted({
                node_id
                for edge in edges
                for node_id in edge
            })

            start = time.perf_counter()

            with self.driver.session() as session:

                # Load nodes
                for i in range(0, len(ids), 1000):
                    batch = ids[i:i + 1000]

                    session.run(
                        """
                        UNWIND $ids AS id
                        MERGE (u:User {id: id})
                        SET u.group = id % 10
                        """,
                        ids=batch
                    ).consume()

                # Load relationships
                for i in range(0, len(edges), 100):
                    batch = edges[i:i + 100]

                    rows = [
                        {
                            "a": a,
                            "b": b
                        }
                        for a, b in batch
                    ]

                    session.run(
                        """
                        UNWIND $rows AS r
                        MATCH (a:User {id: r.a})
                        MATCH (b:User {id: r.b})
                        MERGE (a)-[:KNOWS]->(b)
                        """,
                        rows=rows
                    ).consume()

            return {
                "nodes": len(ids),
                "relationships": len(edges),
                "load_seconds": time.perf_counter() - start
            }

        def one_hop(self, uid):
            self.run(
                """
                MATCH (:User {id: $id})-[:KNOWS]->(b)
                RETURN b.id
                LIMIT 50
                """,
                id=uid
            )

        def two_hop(self, uid):
            self.run(
                """
                MATCH (:User {id: $id})
                      -[:KNOWS]->()
                      -[:KNOWS]->(b)
                RETURN b.id
                LIMIT 50
                """,
                id=uid
            )

        def three_hop(self, uid):
            self.run(
                """
                MATCH (:User {id: $id})
                      -[:KNOWS]->()
                      -[:KNOWS]->()
                      -[:KNOWS]->(b)
                RETURN b.id
                LIMIT 50
                """,
                id=uid
            )

        def point(self, uid):
            self.run(
                """
                MATCH (u:User {id: $id})
                RETURN u.id, u.group
                """,
                id=uid
            )

        def filtered(self, group):
            self.run(
                """
                MATCH (u:User)
                WHERE u.group = $g
                RETURN u.id
                LIMIT 50
                """,
                g=group
            )

        def aggregate(self):
            self.run(
                """
                MATCH (u:User)
                RETURN u.group AS group,
                       count(*) AS total
                ORDER BY group
                """
            )

        def write(self, uid, value):
            self.run(
                """
                MATCH (u:User {id: $id})
                SET u.benchmark_write = $v
                """,
                id=uid,
                v=value
            )

    return MemgraphAdapter()


# ============================================================
# FalkorDB
# ============================================================

class FalkorAdapter:
    name = "falkordb"

    def __init__(self):
        host = os.environ["FALKORDB_HOST"]
        port = int(os.getenv("FALKORDB_PORT", "6379"))
        username = os.getenv("FALKORDB_USERNAME", "default")
        password = os.environ["FALKORDB_PASSWORD"]

        # Environment variable can override this.
        ssl_enabled = os.getenv(
            "FALKORDB_SSL",
            "false"
        ).lower() == "true"

        self.r = redis.Redis(
            host=host,
            port=port,
            username=username,
            password=password,
            ssl=ssl_enabled,
            decode_responses=True
        )

        self.graph = os.getenv(
            "FALKORDB_GRAPH",
            "benchmark"
        )

        self.r.ping()

    def close(self):
        self.r.close()

    def q(self, query):
        return self.r.execute_command(
            "GRAPH.QUERY",
            self.graph,
            query
        )

    def reset(self):
        try:
            self.q(
                "MATCH (n) DETACH DELETE n"
            )
        except Exception:
            pass

    def indexes(self):
        queries = [
            "CREATE INDEX FOR (u:User) ON (u.id)",
            "CREATE INDEX FOR (u:User) ON (u.group)"
        ]

        for query in queries:
            try:
                self.q(query)
            except Exception:
                pass

    def load(self, edges):
        ids = sorted({
            node_id
            for edge in edges
            for node_id in edge
        })

        start = time.perf_counter()

        # Load nodes in separate UNWIND queries.
        # This avoids redeclaring the same variable in one MERGE.
        for i in range(0, len(ids), 300):
            batch = ids[i:i + 300]

            id_list = ",".join(
                str(node_id)
                for node_id in batch
            )

            query = (
                f"UNWIND [{id_list}] AS id "
                "MERGE (u:User {id: id}) "
                "SET u.group = id % 10"
            )

            self.q(query)

        # Load relationships.
        for i in range(0, len(edges), 100):
            batch = edges[i:i + 100]

            for a, b in batch:
                query = (
                    f"MATCH (a:User {{id: {a}}}) "
                    f"MATCH (b:User {{id: {b}}}) "
                    "MERGE (a)-[:KNOWS]->(b)"
                )

                self.q(query)

        return {
            "nodes": len(ids),
            "relationships": len(edges),
            "load_seconds": time.perf_counter() - start
        }

    def one_hop(self, uid):
        self.q(
            f"""
            MATCH (:User {{id: {uid}}})-[:KNOWS]->(b)
            RETURN b.id
            LIMIT 50
            """
        )

    def two_hop(self, uid):
        self.q(
            f"""
            MATCH (:User {{id: {uid}}})
                  -[:KNOWS]->()
                  -[:KNOWS]->(b)
            RETURN b.id
            LIMIT 50
            """
        )

    def three_hop(self, uid):
        self.q(
            f"""
            MATCH (:User {{id: {uid}}})
                  -[:KNOWS]->()
                  -[:KNOWS]->()
                  -[:KNOWS]->(b)
            RETURN b.id
            LIMIT 50
            """
        )

    def point(self, uid):
        self.q(
            f"""
            MATCH (u:User {{id: {uid}}})
            RETURN u.id, u.group
            """
        )

    def filtered(self, group):
        self.q(
            f"""
            MATCH (u:User)
            WHERE u.group = {group}
            RETURN u.id
            LIMIT 50
            """
        )

    def aggregate(self):
        self.q(
            """
            MATCH (u:User)
            RETURN u.group, count(*)
            ORDER BY u.group
            """
        )

    def write(self, uid, value):
        self.q(
            f"""
            MATCH (u:User {{id: {uid}}})
            SET u.benchmark_write = {value}
            """
        )


# ============================================================
# ArangoDB
# ============================================================

class ArangoAdapter:
    name = "arangodb"

    def __init__(self):
        self.client = ArangoClient(
            hosts=os.environ["ARANGO_URL"]
        )

        self.db = self.client.db(
            os.getenv(
                "ARANGO_DB",
                "_system"
            ),
            username=os.environ["ARANGO_USER"],
            password=os.environ["ARANGO_PASSWORD"]
        )

        self.db.version()

    def close(self):
        pass

    def reset(self):
        for collection in ["knows", "users"]:
            try:
                self.db.delete_collection(
                    collection,
                    ignore_missing=True
                )
            except Exception:
                pass

        self.db.create_collection("users")
        self.db.create_collection(
            "knows",
            edge=True
        )

        try:
            self.db.graph("benchmark_graph")
        except Exception:
            self.db.create_graph(
                "benchmark_graph",
                edge_definitions=[
                    {
                        "edge_collection": "knows",
                        "from_vertex_collections": ["users"],
                        "to_vertex_collections": ["users"]
                    }
                ]
            )

    def indexes(self):
        users = self.db.collection("users")

        index_specs = [
            {
                "type": "persistent",
                "fields": ["id"],
                "unique": True
            },
            {
                "type": "persistent",
                "fields": ["group"]
            }
        ]

        for spec in index_specs:
            try:
                users.add_index(spec)
            except Exception:
                pass

    def load(self, edges):
        ids = sorted({
            node_id
            for edge in edges
            for node_id in edge
        })

        start = time.perf_counter()

        # Nodes
        self.db.collection("users").import_bulk(
            [
                {
                    "_key": str(node_id),
                    "id": node_id,
                    "group": node_id % 10
                }
                for node_id in ids
            ],
            on_duplicate="ignore"
        )

        # Relationships
        self.db.collection("knows").import_bulk(
            [
                {
                    "_key": f"{a}_{b}",
                    "_from": f"users/{a}",
                    "_to": f"users/{b}"
                }
                for a, b in edges
            ],
            on_duplicate="ignore"
        )

        return {
            "nodes": len(ids),
            "relationships": len(edges),
            "load_seconds": time.perf_counter() - start
        }

    def aql(self, query, bind=None):
        return list(
            self.db.aql.execute(
                query,
                bind_vars=bind or {}
            )
        )

    # --------------------------------------------------------
    # 1-hop
    # --------------------------------------------------------

    def one_hop(self, uid):
        self.aql(
            """
            WITH users
            FOR v IN 1..1 OUTBOUND CONCAT('users/', @u) knows
                LIMIT 50
                RETURN v.id
            """,
            {"u": uid}
        )

    # --------------------------------------------------------
    # 2-hop
    # --------------------------------------------------------

    def two_hop(self, uid):
        self.aql(
            """
            WITH users
            FOR v IN 2..2 OUTBOUND CONCAT('users/', @u) knows
                LIMIT 50
                RETURN v.id
            """,
            {"u": uid}
        )

    # --------------------------------------------------------
    # 3-hop
    # --------------------------------------------------------

    def three_hop(self, uid):
        self.aql(
            """
            WITH users
            FOR v IN 3..3 OUTBOUND CONCAT('users/', @u) knows
                LIMIT 50
                RETURN v.id
            """,
            {"u": uid}
        )

    # --------------------------------------------------------
    # Point lookup
    # --------------------------------------------------------

    def point(self, uid):
        self.aql(
            """
            FOR x IN users
                FILTER x.id == @u
                RETURN x
            """,
            {"u": uid}
        )

    # --------------------------------------------------------
    # Filtered lookup
    # --------------------------------------------------------

    def filtered(self, group):
        self.aql(
            """
            FOR x IN users
                FILTER x.group == @g
                LIMIT 50
                RETURN x.id
            """,
            {"g": group}
        )

    # --------------------------------------------------------
    # Aggregation
    # --------------------------------------------------------

    def aggregate(self):
        self.aql(
            """
            FOR x IN users
                COLLECT g = x.group WITH COUNT INTO c
                SORT g
                RETURN {
                    group: g,
                    total: c
                }
            """
        )

    # --------------------------------------------------------
    # Write
    # --------------------------------------------------------

    def write(self, uid, value):
        self.aql(
            """
            FOR x IN users
                FILTER x.id == @u
                UPDATE x WITH {
                    benchmark_write: @v
                } IN users
            """,
            {
                "u": uid,
                "v": value
            }
        )


# ============================================================
# Database selector
# ============================================================

def get(name):
    name = name.lower().strip()

    if name == "cognodb":
        return cognodb()

    if name == "neo4j":
        return neo4j()

    if name == "memgraph":
        return memgraph()

    if name == "falkordb":
        return FalkorAdapter()

    if name == "arangodb":
        return ArangoAdapter()

    raise SystemExit(
        "Use cognodb, neo4j, memgraph, falkordb, or arangodb"
    )