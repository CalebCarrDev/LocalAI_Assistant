from typing import List, Optional
from datetime import datetime, timedelta

from memory.models import Memory, MemoryType, MemoryCategory
from memory.manager import MemoryManager
from config.settings import MAX_MEMORY_RESULTS


class MemoryRetriever:
    """
    Retrieves relevant memories for context.
    Uses semantic similarity, importance, recency, and access frequency.
    """

    def __init__(self, memory_manager: Optional[MemoryManager] = None):
        """
        Initialize retriever.
        
        Args:
            memory_manager: Memory manager instance. If None, uses global instance.
        """
        if memory_manager is None:
            from memory.manager import get_memory_manager
            memory_manager = get_memory_manager()
        
        self.memory_manager = memory_manager

    def retrieve(
        self,
        query: str,
        memory_type: Optional[MemoryType] = None,
        category: Optional[MemoryCategory] = None,
        limit: Optional[int] = None
    ) -> List[Memory]:
        """
        Retrieve memories relevant to the query.
        
        Args:
            query: Search query
            memory_type: Optional memory type filter
            category: Optional category filter
            limit: Maximum results (defaults to MAX_MEMORY_RESULTS)
            
        Returns:
            List of relevant memories, ranked by relevance score
        """
        if limit is None:
            limit = MAX_MEMORY_RESULTS

        # Get candidate memories
        candidates = self.memory_manager.search(
            query=query,
            memory_type=memory_type,
            category=category,
            min_importance=3,
            limit=limit * 2  # Get more candidates for ranking
        )

        # Rank by relevance
        ranked = self._rank_memories(candidates, query)

        # Return top results
        return ranked[:limit]

    def retrieve_for_context(self, user_input: str, limit: Optional[int] = None) -> List[Memory]:
        """
        Retrieve memories specifically for adding to agent context.
        Prioritizes high-importance, recent, and frequently accessed memories.
        
        Args:
            user_input: Current user request
            limit: Maximum results (defaults to MAX_MEMORY_RESULTS)
            
        Returns:
            List of relevant memories for context
        """
        if limit is None:
            limit = MAX_MEMORY_RESULTS

        # Get high-importance memories
        memories = self.memory_manager.search(
            min_importance=4,
            limit=limit * 2
        )

        # Rank by relevance to user input
        ranked = self._rank_memories(memories, user_input)

        return ranked[:limit]

    def _rank_memories(self, memories: List[Memory], query: str) -> List[Memory]:
        """
        Rank memories by relevance score.
        
        Score formula:
        semantic_similarity (0-1) +
        importance (0-5 normalized to 0-1) +
        recency (0-1) +
        access_frequency (0-1)
        
        Args:
            memories: List of memories to rank
            query: Query string for semantic similarity
            
        Returns:
            Ranked list of memories
        """
        scored = []
        now = datetime.utcnow()

        for memory in memories:
            # Semantic similarity (TODO: use embeddings)
            semantic_score = self._semantic_similarity(memory.content, query)

            # Importance normalized to 0-1
            importance_score = memory.importance / 5.0

            # Recency: more recent = higher score
            # Decay over 30 days
            days_since_access = (now - memory.last_accessed_at).days
            recency_score = max(0, 1 - (days_since_access / 30))

            # Access frequency: more accesses = higher score
            # Log scale to prevent domination
            access_score = min(1, memory.access_count / 10)

            # Combined score
            total_score = (
                semantic_score * 0.4 +
                importance_score * 0.3 +
                recency_score * 0.2 +
                access_score * 0.1
            )

            scored.append((memory, total_score))

        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)

        return [memory for memory, score in scored]

    def _semantic_similarity(self, content: str, query: str) -> float:
        """
        Calculate semantic similarity between content and query.
        Simple word overlap for now.
        TODO: Use embedding similarity via Ollama.
        
        Args:
            content: Memory content
            query: Search query
            
        Returns:
            Similarity score 0-1
        """
        if not content or not query:
            return 0.0

        content_words = set(content.lower().split())
        query_words = set(query.lower().split())

        if not query_words:
            return 0.0

        # Jaccard similarity
        intersection = content_words.intersection(query_words)
        union = content_words.union(query_words)

        if not union:
            return 0.0

        return len(intersection) / len(union)

    def format_memories_for_context(self, memories: List[Memory]) -> str:
        """
        Format memories as a string for inclusion in agent context.
        
        Args:
            memories: List of memories to format
            
        Returns:
            Formatted string
        """
        if not memories:
            return ""

        lines = ["RELEVANT MEMORIES:"]
        for i, memory in enumerate(memories, 1):
            lines.append(f"{i}. {memory.content}")

        return "\n".join(lines)
