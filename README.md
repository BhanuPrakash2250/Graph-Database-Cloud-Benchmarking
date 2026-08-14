Yes — here is the entire README in one block. Copy everything below and replace your current README.md.

# CognoDB Cloud Graph Database Benchmark


A reproducible benchmark comparing CognoDB Cloud with Neo4j, Memgraph, FalkorDB, and ArangoDB using the same public graph dataset and the same workload family.


The goal of this project is not to declare a universal winner. The goal is to provide a transparent, reproducible comparison and document the observed performance, methodology, and limitations.


---


## 1. Platforms


This benchmark compares:


- CognoDB Cloud
- Neo4j Aura
- Memgraph
- FalkorDB
- ArangoDB


---


## 2. Dataset


The benchmark uses the SNAP `soc-Epinions1` social network dataset.


Dataset source:


- SNAP: https://snap.stanford.edu/data/soc-Epinions1.html
- Dataset file: https://snap.stanford.edu/data/soc-Epinions1.txt.gz


The benchmark preparation script uses the first 120,000 source relationships and applies deterministic sorting and deduplication.


### Final dataset


| Metric | Value |
|---|---:|
| Nodes | 12,399 |
| Relationships | 120,000 |


The logical graph model is:


```text
(:User {id})-[:KNOWS]->(:User {id})

Each user also receives a deterministic group property:

group = id % 10

ArangoDB uses an equivalent representation with:

users = vertex collection
knows = edge collection
3. Benchmark Methodology

The same dataset and equivalent logical workloads were used across all five platforms.

The benchmark was executed from the same client environment.

Read workloads

The following workloads were measured:

1-hop traversal
2-hop traversal
3-hop traversal
Point lookup
Filtered lookup
Aggregation

Each read workload contains:

100 measured iterations

Warm-up operations are executed before measurements.

The benchmark records:

Mean latency
p50 latency
p95 latency
Minimum latency
Maximum latency
Errors

All latency values are reported in milliseconds.

4. Mixed Workload

The mixed workload uses:

Parameter	Value
Concurrent clients	10
Read ratio	70%
Write ratio	30%
Operations	300

Throughput is reported as queries/operations per second.

5. Read Latency Results — p50

All values are milliseconds.

Platform	1-hop	2-hop	3-hop	Point Lookup	Filtered Lookup	Aggregation
CognoDB	383.741	399.886	403.872	399.801	322.449	322.458
Neo4j	72.483	71.991	72.110	71.957	73.324	72.855
Memgraph	207.314	207.345	207.449	207.013	208.546	210.897
FalkorDB	35.009	34.812	34.798	34.631	34.696	36.627
ArangoDB	274.523	274.710	274.929	274.323	274.625	279.731
6. Read Latency Results — p95

All values are milliseconds.

Platform	1-hop	2-hop	3-hop	Point Lookup	Filtered Lookup	Aggregation
CognoDB	418.499	450.898	421.583	422.400	431.344	408.667
Neo4j	75.635	75.833	75.598	73.995	77.060	78.638
Memgraph	224.151	209.210	210.826	208.894	209.525	244.577
FalkorDB	36.531	35.922	35.912	35.683	35.678	37.405
ArangoDB	373.657	354.515	367.707	366.660	386.070	364.301
7. Mixed Workload Results
Platform	Concurrency	Read Ratio	Write Ratio	Operations	Elapsed Seconds	Throughput QPS
CognoDB	10	70%	30%	300	55.3642	5.419
Neo4j	10	70%	30%	300	3.23435	92.754
Memgraph	10	70%	30%	300	7.20928	41.613
FalkorDB	10	70%	30%	300	3.44767	87.015
ArangoDB	10	70%	30%	300	9.78283	30.666
8. Data Loading Results

The completed benchmark runs produced the following load measurements:

Platform	Nodes	Relationships	Load Time (seconds)
CognoDB	12,399	120,000	1343.807
Neo4j	12,399	120,000	960.246
Memgraph	12,399	120,000	667.090
FalkorDB	12,399	120,000	1097.992
ArangoDB	12,399	120,000	Not recorded in the available benchmark output

ArangoDB's benchmark and result file were completed successfully, but its original loading time was not available in the collected output.

This value is therefore intentionally not estimated.

9. Benchmark Results Analysis
Read latency

In this benchmark run, FalkorDB produced the lowest observed read latency.

Its p50 latency was approximately:

35 ms

across the tested workloads.

Neo4j was the second fastest, with p50 values around:

72–73 ms

Memgraph produced p50 values around:

207–211 ms

ArangoDB produced p50 values around:

274–280 ms

CognoDB produced p50 values between approximately:

322–404 ms

depending on the workload.

Mixed workload throughput

Neo4j produced the highest observed throughput:

92.754 QPS

FalkorDB followed with:

87.015 QPS

Memgraph:

41.613 QPS

ArangoDB:

30.666 QPS

CognoDB:

5.419 QPS

These are observations from this specific benchmark configuration and should not be interpreted as universal performance rankings.

10. Fairness

The assignment requires comparable resources across platforms.

Cloud providers do not expose identical free-tier configurations, and their CPU, RAM, storage, networking, and throttling policies can differ.

Therefore this benchmark should be interpreted as a comparison of the selected free/entry-tier configurations rather than a perfectly controlled identical-hardware experiment.

Resource Configuration
Platform	Tier	vCPU	RAM	Storage	Region
CognoDB	c0 / Free	0.5	256 MB	1 GB	Document actual region
Neo4j	Free	Provider-defined	Provider-defined	Provider-defined	Document actual region
Memgraph	Free / Entry	Provider-defined	Provider-defined	Provider-defined	Document actual region
FalkorDB	Free / Entry	Provider-defined	Provider-defined	Provider-defined	Document actual region
ArangoDB	Free / Entry	Provider-defined	Provider-defined	Provider-defined	Document actual region

Where providers did not expose exact equivalent resource specifications, the provider's documented limits should be recorded rather than estimated.

11. Query Equivalence

The benchmark uses equivalent logical operations.

1-hop
MATCH (:User {id:$id})-[:KNOWS]->(b)
RETURN b.id
LIMIT 50
2-hop
MATCH (:User {id:$id})-[:KNOWS]->()-[:KNOWS]->(b)
RETURN b.id
LIMIT 50
3-hop
MATCH (:User {id:$id})-[:KNOWS]->()-[:KNOWS]->()-[:KNOWS]->(b)
RETURN b.id
LIMIT 50
Point lookup
MATCH (u:User {id:$id})
RETURN u.id, u.group
Filtered lookup
MATCH (u:User)
WHERE u.group=$group
RETURN u.id
LIMIT 50
Aggregation
MATCH (u:User)
RETURN u.group AS group, count(*) AS total
ORDER BY group

The benchmark adapters translate these logical workloads into the query language or API used by each database.

12. Indexing

The benchmark uses indexes where supported by the platform.

The main indexed properties are:

User.id
User.group

For platforms with different indexing syntax, the equivalent index is created using the platform-specific mechanism.

Index creation failures or unsupported index syntax are not silently represented as successful indexing.

13. Warm-up

Each read workload performs warm-up operations before the measured iterations.

This reduces the influence of first-request initialization and connection setup.

The reported read latency values should therefore be considered warm-workload measurements.

Cold-start performance was not included in the main results.

14. Limitations

Several factors limit the conclusions that can be drawn from this benchmark.

Different cloud resources

Free and entry tiers do not necessarily provide identical CPU, memory, storage, or networking resources.

Network latency

The databases are managed services hosted in cloud environments. Network distance between the benchmark client and each provider can influence latency.

Single client environment

All workloads were initiated from the same client environment, but this does not eliminate differences in network routing.

Dataset size

The benchmark uses a 120,000-relationship sample rather than the complete source dataset.

Concurrency

The mixed workload was tested at:

10 concurrent clients

A larger concurrency sweep such as 1 / 10 / 40 clients would provide additional information but was not included in the completed run.

Provider-specific limitations

Managed services may apply throttling, resource limits, connection limits, or other policies that are outside the benchmark harness.

Load time

The loading implementations are driver-based and differ slightly between platforms because each provider has different APIs and bulk-loading capabilities.

Therefore, load-time comparisons should be treated separately from pure query latency comparisons.

15. Reproducibility
Requirements

Python 3.11+ is recommended.

Create the virtual environment:

python -m venv .venv

Activate it:

.venv\Scripts\activate

Install dependencies:

pip install -r requirements.txt
16. Prepare Dataset

Run:

python scripts/prepare_dataset.py

Expected dataset size:

Nodes: 12,399
Relationships: 120,000
17. Environment Variables

Database credentials must be supplied through environment variables.

Example:

COGNODB_URI=bolt+s://...
COGNODB_USER=cognodb
COGNODB_PASSWORD=...


NEO4J_URI=neo4j+s://...
NEO4J_USER=neo4j
NEO4J_PASSWORD=...


MEMGRAPH_HOST=...
MEMGRAPH_PORT=7687
MEMGRAPH_USER=...
MEMGRAPH_PASSWORD=...


FALKORDB_HOST=...
FALKORDB_PORT=6379
FALKORDB_USERNAME=...
FALKORDB_PASSWORD=...


ARANGO_URL=https://...
ARANGO_DB=...
ARANGO_USER=...
ARANGO_PASSWORD=...

Actual credentials must never be committed to GitHub.

Use .env.example for documentation.

18. Load Data

Run each database separately.

python scripts/load_database.py cognodb
python scripts/load_database.py neo4j
python scripts/load_database.py memgraph
python scripts/load_database.py falkordb
python scripts/load_database.py arangodb
19. Run Benchmark
python scripts/run_benchmark.py cognodb
python scripts/run_benchmark.py neo4j
python scripts/run_benchmark.py memgraph
python scripts/run_benchmark.py falkordb
python scripts/run_benchmark.py arangodb

Each command produces a JSON result under:

results/
20. Generate Summary

Run:

python scripts/summarize_results.py

This produces the combined result matrix:

results/results_matrix.csv

The individual benchmark outputs are:

results/cognodb.json
results/neo4j.json
results/memgraph.json
results/falkordb.json
results/arangodb.json
21. Project Structure
cognodb-benchmark-assignment/
│
├── data/
│
├── results/
│   ├── cognodb.json
│   ├── neo4j.json
│   ├── memgraph.json
│   ├── falkordb.json
│   ├── arangodb.json
│   └── results_matrix.csv
│
├── scripts/
│   ├── prepare_dataset.py
│   ├── load_database.py
│   ├── run_benchmark.py
│   └── summarize_results.py
│
├── src/
│   ├── adapters.py
│   ├── dataset.py
│   ├── metrics.py
│   └── neo4j_adapter.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
22. Security

No passwords, API keys, or private connection credentials should be included in the repository.

Before pushing to GitHub, verify:

git status

Make sure .env is ignored.

Search for potentially exposed credentials:

git grep -n "PASSWORD"
git grep -n "API_KEY"
git grep -n "bolt+s://"

Connection strings containing real credentials must be removed.

Only placeholder examples should remain.

23. Reproducibility Notes

The benchmark is designed so that another user can:

Clone the repository.
Create free/entry-tier database instances.
Configure environment variables.
Prepare the dataset.
Load the dataset.
Run each benchmark.
Generate the result matrix.

The benchmark scripts are responsible for database-specific loading and query execution while maintaining the same logical workload definitions.

24. Results Interpretation

The results show that database performance can vary significantly under the tested configurations.

FalkorDB showed the lowest measured read latency in this run, while Neo4j produced the highest mixed-workload throughput.

However, these results do not establish that FalkorDB or Neo4j will outperform the other systems for every workload.

Different applications may have different requirements:

Deep graph traversal
Point lookups
Filtering
Aggregation
High write throughput
High concurrency
Large datasets
Low operational overhead

A database that performs well for one workload may not perform equally well for another.

25. Conclusion

This benchmark provides an automated and reproducible comparison of five graph database platforms using a common public dataset and equivalent workload definitions.

The benchmark measures:

Data loading
1-hop traversal
2-hop traversal
3-hop traversal
Point lookup
Filtered lookup
Aggregation
Mixed read/write throughput
p50 latency
p95 latency

The main result of this experiment is not simply which database is fastest.

It demonstrates the importance of:

Consistent datasets
Equivalent workloads
Warm-up procedures
Percentile-based latency reporting
Resource documentation
Reproducible automation
Honest limitations

The benchmark harness can also be extended with additional graph databases, concurrency levels, datasets, and workloads.

26. Benchmark Files

The repository contains the raw benchmark results:

results/cognodb.json
results/neo4j.json
results/memgraph.json
results/falkordb.json
results/arangodb.json

and the combined matrix:

results/results_matrix.csv

These files allow the reported tables to be independently inspected and reproduced.
