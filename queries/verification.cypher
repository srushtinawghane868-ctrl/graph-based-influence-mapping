// ==============================================================================
// 01. COUNT TOTAL NODES & RELATIONSHIPS
// ==============================================================================

MATCH (p:Person)
RETURN count(p) AS total_persons;

MATCH ()-[r:FOLLOWS]->()
RETURN count(r) AS total_follows_relationships;

// ==============================================================================
// 02. CHECK FOR DUPLICATES OR ANOMALIES
// ==============================================================================

// Verify no self-loops
MATCH (p:Person)-[r:FOLLOWS]->(p)
RETURN count(r) AS self_loops_count;

// Sample 10 relationships with source and target names
MATCH (s:Person)-[r:FOLLOWS]->(t:Person)
RETURN s.id AS source_id, s.name AS source_name, 
       t.id AS target_id, t.name AS target_name, 
       r.weight AS weight
LIMIT 10;

// ==============================================================================
// 03. TOP 10 ACCOUNTS BY IN-DEGREE (FOLLOWER COUNT)
// ==============================================================================

MATCH (p:Person)
OPTIONAL MATCH ()-[in:FOLLOWS]->(p)
WITH p, count(in) AS follower_count
ORDER BY follower_count DESC
LIMIT 10
RETURN p.id AS person_id, p.name AS name, follower_count;

