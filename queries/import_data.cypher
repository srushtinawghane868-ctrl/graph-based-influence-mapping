// ==============================================================================
// 01. CONSTRAINT & INDEX CREATION
// Ensures data integrity and speeds up MERGE operations
// ==============================================================================

CREATE CONSTRAINT unique_person_id IF NOT EXISTS
FOR (p:Person) REQUIRE p.id IS UNIQUE;

CREATE INDEX person_name_idx IF NOT EXISTS
FOR (p:Person) ON (p.name);

// ==============================================================================
// 02. BATCH LOAD CSV QUERY (For Neo4j Browser or Cypher Shell)
// Note: Place social_network.csv in the Neo4j import directory
// ==============================================================================

LOAD CSV WITH HEADERS FROM 'file:///social_network.csv' AS row
MERGE (src:Person {id: row.source})
ON CREATE SET src.name = row.source_name
MERGE (tgt:Person {id: row.target})
ON CREATE SET tgt.name = row.target_name
MERGE (src)-[r:FOLLOWS]->(tgt)
ON CREATE SET r.weight = toFloat(row.weight);

// ==============================================================================
// 03. PARAMETERIZED BATCH INSERT (Used by Python neo4j driver)
// ==============================================================================

// UNWIND $batch AS row
// MERGE (src:Person {id: row.source})
//   ON CREATE SET src.name = row.source_name
// MERGE (tgt:Person {id: row.target})
//   ON CREATE SET tgt.name = row.target_name
// MERGE (src)-[r:FOLLOWS]->(tgt)
//   ON CREATE SET r.weight = toFloat(row.weight);

