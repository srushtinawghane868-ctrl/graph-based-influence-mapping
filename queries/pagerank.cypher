// ==============================================================================
// 01. STREAM PAGERANK SCORES (Read-only execution)
// Inspect top influencers without modifying graph properties
// ==============================================================================

CALL gds.pageRank.stream('socialGraph', {
    maxIterations: 20,
    dampingFactor: 0.85,
    relationshipWeightProperty: 'weight'
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).id AS person_id,
       gds.util.asNode(nodeId).name AS name,
       score AS pagerank
ORDER BY pagerank DESC
LIMIT 10;

// ==============================================================================
// 02. WRITE PAGERANK SCORES TO PERSON NODES
// Persists the calculated PageRank score directly onto (p:Person).pagerank
// ==============================================================================

CALL gds.pageRank.write('socialGraph', {
    maxIterations: 20,
    dampingFactor: 0.85,
    relationshipWeightProperty: 'weight',
    writeProperty: 'pagerank'
})
YIELD nodePropertiesWritten, ranIterations, didConverge, computeMillis, postProcessingMillis;

// ==============================================================================
// 03. VERIFY PERSISTED SCORES
// ==============================================================================

MATCH (p:Person)
WHERE p.pagerank IS NOT NULL
RETURN p.id AS person_id, p.name AS name, p.pagerank AS pagerank
ORDER BY pagerank DESC
LIMIT 10;

