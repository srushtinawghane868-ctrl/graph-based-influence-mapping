// ==============================================================================
// 01. COMPREHENSIVE CENTRALITY COMPARISON
// Compares PageRank, In-Degree (followers), and Out-Degree (following)
// ==============================================================================

MATCH (p:Person)
OPTIONAL MATCH ()-[in:FOLLOWS]->(p)
OPTIONAL MATCH (p)-[out:FOLLOWS]->()
WITH p, 
     count(DISTINCT in) AS in_degree, 
     count(DISTINCT out) AS out_degree,
     coalesce(p.pagerank, 0.0) AS pagerank
RETURN p.id AS person_id,
       p.name AS name,
       in_degree,
       out_degree,
       round(pagerank, 5) AS pagerank
ORDER BY pagerank DESC
LIMIT 20;

// ==============================================================================
// 02. INFLUENCE EFFICIENCY / RATIO ANALYSIS
// Identifies accounts whose PageRank exceeds raw follower counts (quality > quantity)
// ==============================================================================

MATCH (p:Person)
OPTIONAL MATCH ()-[in:FOLLOWS]->(p)
WITH p, count(DISTINCT in) AS in_degree, coalesce(p.pagerank, 0.0) AS pagerank
WHERE in_degree > 0
RETURN p.id AS person_id,
       p.name AS name,
       in_degree,
       round(pagerank, 5) AS pagerank,
       round(pagerank / in_degree, 5) AS influence_per_follower
ORDER BY influence_per_follower DESC
LIMIT 10;

// ==============================================================================
// 03. NEO4J BROWSER VISUALIZATION QUERY
// Returns top 5 influencers and their 1-hop follower network for visual display
// ==============================================================================

MATCH (influencer:Person)
WHERE influencer.pagerank IS NOT NULL
WITH influencer
ORDER BY influencer.pagerank DESC
LIMIT 5
MATCH (follower:Person)-[r:FOLLOWS]->(influencer)
RETURN influencer, r, follower
LIMIT 100;

