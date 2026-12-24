// ==============================================================================
// 01. CHECK EXISTING PROJECTIONS
// ==============================================================================

CALL gds.graph.exists('socialGraph')
YIELD graphName, exists;

// ==============================================================================
// 02. DROP GRAPH PROJECTION IF IT ALREADY EXISTS
// ==============================================================================

CALL gds.graph.drop('socialGraph', false)
YIELD graphName;

// ==============================================================================
// 03. CREATE NATIVE GDS GRAPH PROJECTION
// Projects Person nodes and directed FOLLOWS relationships into memory
// ==============================================================================

CALL gds.graph.project(
    'socialGraph',
    'Person',
    {
        FOLLOWS: {
            type: 'FOLLOWS',
            orientation: 'NATURAL',
            properties: ['weight']
        }
    }
)
YIELD graphName, nodeCount, relationshipCount, projectMillis;

// ==============================================================================
// 04. VERIFY PROJECTION DETAILS
// ==============================================================================

CALL gds.graph.list('socialGraph')
YIELD graphName, nodeCount, relationshipCount, memoryUsage, creationTime;

