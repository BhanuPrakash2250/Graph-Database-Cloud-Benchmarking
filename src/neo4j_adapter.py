import os, time
from neo4j import GraphDatabase

class Neo4jAdapter:
    def __init__(self, name, uri, user, password):
        self.name = name
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def run(self, q, **params):
        with self.driver.session() as s:
            return s.run(q, **params).consume()

    def reset(self):
        self.run("MATCH (n) DETACH DELETE n")

    def indexes(self):
        for q in [
            "CREATE INDEX user_id_idx IF NOT EXISTS FOR (u:User) ON (u.id)",
            "CREATE INDEX user_group_idx IF NOT EXISTS FOR (u:User) ON (u.group)"
        ]:
            try: self.run(q)
            except Exception: pass

    def load(self, edges):
        ids = sorted({x for e in edges for x in e})
        t = time.perf_counter()
        with self.driver.session() as s:
            for i in range(0, len(ids), 1000):
                s.run("UNWIND $ids AS id MERGE (u:User {id:id}) SET u.group=id % 10",
                      ids=ids[i:i+1000]).consume()
            for i in range(0, len(edges), 100):
                rows = [{"a":a, "b":b} for a,b in edges[i:i+100]]
                s.run("""UNWIND $rows AS r
                         MATCH (a:User {id:r.a}), (b:User {id:r.b})
                         MERGE (a)-[:KNOWS]->(b)""", rows=rows).consume()
        return {"nodes": len(ids), "relationships": len(edges),
                "load_seconds": time.perf_counter()-t}

    def one_hop(self, uid):
        self.run("MATCH (:User {id:$id})-[:KNOWS]->(b) RETURN b.id LIMIT 50", id=uid)

    def two_hop(self, uid):
        self.run("MATCH (:User {id:$id})-[:KNOWS]->()-[:KNOWS]->(b) RETURN b.id LIMIT 50", id=uid)

    def three_hop(self, uid):
        self.run("MATCH (:User {id:$id})-[:KNOWS]->()-[:KNOWS]->()-[:KNOWS]->(b) RETURN b.id LIMIT 50", id=uid)

    def point(self, uid):
        self.run("MATCH (u:User {id:$id}) RETURN u.id,u.group", id=uid)

    def filtered(self, group):
        self.run("MATCH (u:User) WHERE u.group=$g RETURN u.id LIMIT 50", g=group)

    def aggregate(self):
        self.run("MATCH (u:User) RETURN u.group,count(*) ORDER BY u.group")

    def write(self, uid, value):
        self.run("MATCH (u:User {id:$id}) SET u.benchmark_write=$v", id=uid, v=value)

def from_env(prefix, name, default_user):
    return Neo4jAdapter(
        name,
        os.environ[f"{prefix}_URI"],
        os.getenv(f"{prefix}_USER", default_user),
        os.environ[f"{prefix}_PASSWORD"]
    )
