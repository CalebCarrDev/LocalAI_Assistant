from typing import List, Optional
from datetime import datetime, timedelta

from memory.models import Memory, MemoryCandidate
from config.settings import MEMORY_IMPORTANCE_THRESHOLD, MEMORY_DEBUG_MODE


class MemoryScorer:
    """
    Evaluates importance and confidence of memory candidates.
    Enforces thresholds and provides scoring logic.
    """

    def __init__(self):
        """Initialize memory scorer."""
        self.importance_threshold = MEMORY_IMPORTANCE_THRESHOLD

    def evaluate_candidate(self, candidate: MemoryCandidate) -> dict:
        """
        Evaluate a memory candidate and determine if it should be stored.
        
        Args:
            candidate: MemoryCandidate to evaluate
            
        Returns:
            Dict with evaluation results:
            {
                "should_store": bool,
                "importance": int,
                "confidence": float,
                "reason": str
            }
        """
        # Check importance threshold
        if candidate.importance < self.importance_threshold:
            return {
                "should_store": False,
                "importance": candidate.importance,
                "confidence": candidate.confidence,
                "reason": f"Importance {candidate.importance} below threshold {self.importance_threshold}"
            }

        # Check confidence
        if candidate.confidence < 0.5:
            return {
                "should_store": False,
                "importance": candidate.importance,
                "confidence": candidate.confidence,
                "reason": f"Confidence {candidate.confidence} too low"
            }

        # Check content length (too short = likely trivial)
        if len(candidate.content) < 10:
            return {
                "should_store": False,
                "importance": candidate.importance,
                "confidence": candidate.confidence,
                "reason": "Content too short"
            }

        # Check for trivial patterns
        if self._is_trivial(candidate.content):
            return {
                "should_store": False,
                "importance": candidate.importance,
                "confidence": candidate.confidence,
                "reason": "Content appears trivial"
            }

        # Passed all checks
        return {
            "should_store": True,
            "importance": candidate.importance,
            "confidence": candidate.confidence,
            "reason": candidate.reason
        }

    def evaluate_candidates(self, candidates: List[MemoryCandidate]) -> List[dict]:
        """
        Evaluate multiple memory candidates.
        
        Args:
            candidates: List of MemoryCandidates to evaluate
            
        Returns:
            List of evaluation result dicts
        """
        results = []
        for candidate in candidates:
            result = self.evaluate_candidate(candidate)
            result["content"] = candidate.content
            results.append(result)

        if MEMORY_DEBUG_MODE:
            approved = sum(1 for r in results if r["should_store"])
            print(f"[Memory Scorer] Evaluated {len(candidates)} candidates, {approved} approved")

        return results

    def _is_trivial(self, content: str) -> bool:
        """
        Check if content is trivial and not worth storing.
        
        Args:
            content: Memory content
            
        Returns:
            True if trivial
        """
        content_lower = content.lower()

        # Trivial phrases
        trivial_phrases = [
            "thanks",
            "thank you",
            "ok",
            "okay",
            "sure",
            "alright",
            "got it",
            "understood",
            "what's the weather",
            "what time is it",
            "check my email",
            "hello",
            "hi",
            "bye",
            "goodbye",
        ]

        for phrase in trivial_phrases:
            if content_lower == phrase or content_lower.startswith(phrase + " "):
                return True

        return False

    def calculate_relevance_score(
        self,
        memory: Memory,
        query: str,
        recency_weight: float = 0.2,
        access_weight: float = 0.1
    ) -> float:
        """
        Calculate relevance score for a memory given a query.
        Used for ranking retrieved memories.
        
        Args:
            memory: Memory to score
            query: Search query
            recency_weight: Weight for recency factor
            access_weight: Weight for access frequency
            
        Returns:
            Relevance score 0-1
        """
        # Semantic similarity (simplified - word overlap)
        semantic_score = self._semantic_similarity(memory.content, query)

        # Importance normalized
        importance_score = memory.importance / 5.0

        # Recency score
        now = datetime.utcnow()
        days_since_access = (now - memory.last_accessed_at).days
        recency_score = max(0, 1 - (days_since_access / 30))

        # Access frequency score
        access_score = min(1, memory.access_count / 10)

        # Combined score
        total_score = (
            semantic_score * 0.4 +
            importance_score * 0.3 +
            recency_score * recency_weight +
            access_score * access_weight
        )

        return total_score

    def _semantic_similarity(self, content: str, query: str) -> float:
        """
        Calculate semantic similarity using word overlap.
        TODO: Replace with embedding similarity.
        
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

        intersection = content_words.intersection(query_words)
        union = content_words.union(query_words)

        if not union:
            return 0.0

        return len(intersection) / len(union)
