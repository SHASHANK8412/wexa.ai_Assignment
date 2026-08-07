# Benchmark Results

## Data Loading

| Platform | Nodes/sec | Rels/sec | Total load time |
|---|---|---|---|
| arangodb | 131.7 | 1911.9 | 53.9s |
| cognodb | 198.0 | 2873.2 | 35.8s |
| falkordb | 1001.5 | 14535.5 | 7.1s |
| memgraph | 524.6 | 7613.4 | 13.5s |
| neo4j_aura | 96.0 | 1393.6 | 73.9s |


## Traversals (p50 / p95 latency, ms)

| Platform | 1-hop | 2-hop | 3-hop |
|---|---|---|---|
| arangodb | 310.5 / 403.6 | 313.5 / 483.6 | 375.7 / 920.0 |
| cognodb | 306.6 / 371.5 | 308.5 / 514.5 | N/A (failed) |
| falkordb | 1.1 / 2.3 | 2.1 / 19.0 | N/A (failed) |
| memgraph | 199.1 / 251.4 | 202.3 / 264.1 | 203.0 / 785.8 |
| neo4j_aura | 6.1 / 103.5 | 3.3 / 28.2 | 19.0 / 110.2 |


## Lookups (p50 / p95 latency, ms)

| Platform | Point lookup | Filtered lookup |
|---|---|---|
| arangodb | 307.4 / 411.3 | 266.8 / 314.0 |
| cognodb | N/A (failed) | N/A (failed) |
| falkordb | 1.4 / 2.0 | 1.3 / 3.2 |
| memgraph | 198.7 / 263.4 | 202.6 / 240.8 |
| neo4j_aura | 2.4 / 6.3 | 4.8 / 64.1 |


## Aggregation (p50 / p95 latency, ms)

| Platform | Count by label |
|---|---|
| arangodb | 338.0 / 566.1 |
| cognodb | N/A (failed) |
| falkordb | 1.4 / 2.1 |
| memgraph | 199.8 / 274.6 |
| neo4j_aura | 4.9 / 61.6 |


## Mixed Read/Write Throughput

| Platform | Concurrency | Queries/sec | Read p50/p95 (ms) | Write p50/p95 (ms) |
|---|---|---|---|---|
| arangodb | 1 | 3.0 | 307.8 / 415.8 | 308.2 / 407.9 |
| arangodb | 10 | 35.1 | 267.4 / 312.9 | 268.2 / 311.0 |
| arangodb | 40 | 122.0 | 273.4 / 364.2 | 276.2 / 362.1 |
| cognodb | 1 | N/A (failed) | N/A (failed) | N/A (failed) |
| cognodb | 10 | N/A (failed) | N/A (failed) | N/A (failed) |
| cognodb | 40 | N/A (failed) | N/A (failed) | N/A (failed) |
| falkordb | 1 | 1320.4 | 0.7 / 1.2 | 0.8 / 1.4 |
| falkordb | 10 | 881.4 | 4.3 / 64.9 | 4.9 / 66.4 |
| falkordb | 40 | N/A (failed) | N/A (failed) | N/A (failed) |
| memgraph | 1 | 6.7 | 117.4 / 281.4 | 167.8 / 205.9 |
| memgraph | 10 | 116.0 | 83.4 / 94.0 | 83.2 / 92.1 |
| memgraph | 40 | 446.4 | 85.9 / 106.0 | 85.3 / 103.0 |
| neo4j_aura | 1 | 389.2 | 1.5 / 2.8 | 3.4 / 6.5 |
| neo4j_aura | 10 | 220.5 | 18.0 / 97.3 | 70.7 / 100.8 |
| neo4j_aura | 40 | 194.2 | 167.2 / 390.6 | 281.6 / 604.4 |


## Footprint

| Platform | Footprint data |
|---|---|
| arangodb | {"observable": true, "raw_statistics": {"indexes": {"count": 2, "size": 451298}, "documents_size": 507731, "cache_in_use": false, "cache_size": 0, "cache_usage": 0}} |
| cognodb | {"observable": false, "error": "Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):\n[SSLEOFError] Connection Failed. Please ensure that your database is listening on the correct host and port and that you have enabled encryption if required. Note that the default encryption setting has changed in Neo4j 4.0. See the docs for more information. Failed to establish encrypted connection. (code 8: Exec format error)"} |
| falkordb | {"observable": true, "node_count": 7097, "edge_count": 120989, "memory_usage": "check `redis-cli INFO memory` on the container for exact figures"} |
| memgraph | {"observable": true, "node_count": 7097, "edge_count": 106370, "memory_usage": "not observable (managed free tier)", "stored_size_bytes": "not observable (managed free tier)"} |
| neo4j_aura | {"observable": true, "node_count": 7097, "edge_count": 107774, "memory_usage": "not observable (managed free tier)", "stored_size_bytes": "not observable (managed free tier)"} |


## Errors Encountered (raw, for methodology/caveats section)


**cognodb:**
- 3_hop traversal: Failed to read from defunct connection IPv4Address(('db-82be61c7.databases.cognodb.com', 7687)) (ResolvedIPv4Address(('8.234.181.95', 7687)))
- lookups: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- aggregation: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=1: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=10: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
Connection to 8.234.181.95:7687 closed with incomplete handshake response
- mixed_workload concurrency=40: Couldn't connect to db-82be61c7.databases.cognodb.com:7687 (resolved to ('8.234.181.95:7687',)):
[SSLEOFError] Connection Failed. Please ensure that your database is listening on the correct host and port and that you have enabled encryption if required. Note that the default encryption setting has changed in Neo4j 4.0. See the docs for more information. Failed to establish encrypted connection. (code 8: Exec format error)

**falkordb:**
- 3_hop traversal: Query timed out
- mixed_workload concurrency=40: Max pending queries exceeded