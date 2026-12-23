from typing import List, Optional
from datetime import datetime

from memory.models import Memory, Workflow, MemoryType, MemoryCategory
from memory.storage import MemoryStorage
from config.settings import (
    MEMORY_ENABLED,
    MAX_MEMORIES,
    MAX_MEMORY_RESULTS,
    MEMORY_IMPORTANCE_THRESHOLD,
    MEMORY_DEBUG_MODE,
)


class MemoryManager:
    """
    Main API for memory operations.
    Provides a clean interface for storing, retrieving, and managing memories.
    """

    def __init__(self, storage: Optional[MemoryStorage] = None):
        """
        Initialize memory manager.
        
        Args:
            storage: Storage instance. If None, creates default SQLite storage.
        """
        self.storage = storage or MemoryStorage()
        self.enabled = MEMORY_ENABLED

    # ==========================================================
    # MEMORY STORAGE
    # ==========================================================

    def store(self, memory: Memory) -> bool:
        """
        Store a memory if it meets the importance threshold.
        
        Args:
            memory: Memory to store
            
        Returns:
            True if stored, False if rejected or failed
        """
        if not self.enabled:
            if MEMORY_DEBUG_MODE:
                print("[Memory] Memory system disabled, skipping storage")
            return False

        # Check importance threshold
        if memory.importance < MEMORY_IMPORTANCE_THRESHOLD:
            if MEMORY_DEBUG_MODE:
                print(f"[Memory] Rejected (importance {memory.importance} < threshold {MEMORY_IMPORTANCE_THRESHOLD}): {memory.content[:50]}...")
            return False

        # Check storage limit
        current_count = self.storage.count_memories()
        if current_count >= MAX_MEMORIES:
            if MEMORY_DEBUG_MODE:
                print(f"[Memory] Storage limit reached ({current_count}/{MAX_MEMORIES}), skipping storage")
            return False

        # Check for duplicates
        existing = self._find_duplicate(memory)
        if existing:
            if MEMORY_DEBUG_MODE:
                print(f"[Memory] Duplicate found, updating existing: {existing.id}")
            return self._merge_memory(existing, memory)

        # Store new memory
        success = self.storage.store_memory(memory)
        if success and MEMORY_DEBUG_MODE:
            print(f"[Memory] Stored: {memory.content[:50]}... (importance: {memory.importance})")
        return success

    def get(self, memory_id: str) -> Optional[Memory]:
        """
        Retrieve a memory by ID and update access metadata.
        
        Args:
            memory_id: Memory ID
            
        Returns:
            Memory object or None
        """
        memory = self.storage.get_memory(memory_id)
        if memory:
            # Update access metadata
            memory.last_accessed_at = datetime.utcnow()
            memory.access_count += 1
            self.storage.update_memory(memory)
        return memory

    def update(self, memory: Memory) -> bool:
        """
        Update an existing memory.
        
        Args:
            memory: Memory with updated fields
            
        Returns:
            True if successful
        """
        memory.updated_at = datetime.utcnow()
        return self.storage.update_memory(memory)

    def delete(self, memory_id: str) -> bool:
        """
        Delete a memory (soft delete).
        
        Args:
            memory_id: Memory ID to delete
            
        Returns:
            True if successful
        """
        return self.storage.delete_memory(memory_id)

    # ==========================================================
    # MEMORY SEARCH
    # ==========================================================

    def search(
        self,
        query: Optional[str] = None,
        memory_type: Optional[MemoryType] = None,
        category: Optional[MemoryCategory] = None,
        min_importance: int = 0,
        limit: Optional[int] = None
    ) -> List[Memory]:
        """
        Search memories with filters.
        
        Args:
            query: Optional text query
            memory_type: Filter by memory type
            category: Filter by category
            min_importance: Minimum importance score
            limit: Maximum results (defaults to MAX_MEMORY_RESULTS)
            
        Returns:
            List of matching memories
        """
        if not self.enabled:
            return []

        if limit is None:
            limit = MAX_MEMORY_RESULTS

        memories = self.storage.search_memories(
            query=query,
            memory_type=memory_type,
            category=category,
            min_importance=min_importance,
            limit=limit
        )

        # Update access metadata for retrieved memories
        for memory in memories:
            memory.last_accessed_at = datetime.utcnow()
            memory.access_count += 1
            self.storage.update_memory(memory)

        return memories

    def get_relevant_for_context(self, user_input: str, limit: Optional[int] = None) -> List[Memory]:
        """
        Get memories relevant to the current user input for context.
        This is a simplified version - semantic search will be added later.
        
        Args:
            user_input: Current user request
            limit: Maximum results (defaults to MAX_MEMORY_RESULTS)
            
        Returns:
            List of relevant memories
        """
        if not self.enabled:
            return []

        if limit is None:
            limit = MAX_MEMORY_RESULTS

        # For now, return high-importance memories
        # TODO: Add semantic search using embeddings
        return self.search(
            min_importance=4,
            limit=limit
        )

    def get_all(self, active_only: bool = True) -> List[Memory]:
        """
        Get all memories.
        
        Args:
            active_only: Only return active memories
            
        Returns:
            List of all memories
        """
        return self.storage.get_all_memories(active_only=active_only)

    def count(self, active_only: bool = True) -> int:
        """
        Count total memories.
        
        Args:
            active_only: Only count active memories
            
        Returns:
            Number of memories
        """
        return self.storage.count_memories(active_only=active_only)

    # ==========================================================
    # DUPLICATE DETECTION & MERGING
    # ==========================================================

    def _find_duplicate(self, memory: Memory) -> Optional[Memory]:
        """
        Find existing memory that is similar to the candidate.
        Uses simple content matching for now.
        TODO: Add semantic similarity using embeddings.
        
        Args:
            memory: Candidate memory
            
        Returns:
            Existing memory if duplicate found, None otherwise
        """
        # Get memories of same type and category
        existing = self.storage.search_memories(
            memory_type=memory.memory_type,
            category=memory.category,
            limit=50
        )

        # Simple content similarity check
        for existing_mem in existing:
            if self._is_similar(memory.content, existing_mem.content):
                return existing_mem

        return None

    def _is_similar(self, content1: str, content2: str) -> bool:
        """
        Check if two memory contents are similar.
        Simple word overlap for now.
        TODO: Use semantic similarity with embeddings.
        
        Args:
            content1: First content
            content2: Second content
            
        Returns:
            True if similar
        """
        words1 = set(content1.lower().split())
        words2 = set(content2.lower().split())

        if not words1 or not words2:
            return False

        # Check if significant word overlap
        intersection = words1.intersection(words2)
        overlap_ratio = len(intersection) / min(len(words1), len(words2))

        return overlap_ratio > 0.5

    def _merge_memory(self, existing: Memory, new: Memory) -> bool:
        """
        Merge new memory into existing one.
        Updates confidence and keeps the more important content.
        
        Args:
            existing: Existing memory
            new: New memory to merge
            
        Returns:
            True if successful
        """
        # Keep the higher importance
        if new.importance > existing.importance:
            existing.importance = new.importance

        # Update confidence (average)
        existing.confidence = (existing.confidence + new.confidence) / 2

        # Update timestamp
        existing.updated_at = datetime.utcnow()

        # If new content is more detailed, use it
        if len(new.content) > len(existing.content):
            existing.content = new.content

        return self.storage.update_memory(existing)

    # ==========================================================
    # WORKFLOW STORAGE
    # ==========================================================

    def store_workflow(self, workflow: Workflow) -> bool:
        """
        Store a workflow.
        
        Args:
            workflow: Workflow to store
            
        Returns:
            True if successful
        """
        if not self.enabled:
            return False

        return self.storage.store_workflow(workflow)

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """
        Retrieve a workflow by ID.
        
        Args:
            workflow_id: Workflow ID
            
        Returns:
            Workflow object or None
        """
        return self.storage.get_workflow(workflow_id)

    def get_all_workflows(self, active_only: bool = True) -> List[Workflow]:
        """
        Get all workflows.
        
        Args:
            active_only: Only return active workflows
            
        Returns:
            List of all workflows
        """
        return self.storage.get_all_workflows(active_only=active_only)

    def update_workflow(self, workflow: Workflow) -> bool:
        """
        Update a workflow.
        
        Args:
            workflow: Workflow with updated fields
            
        Returns:
            True if successful
        """
        return self.storage.update_workflow(workflow)

    def delete_workflow(self, workflow_id: str) -> bool:
        """
        Delete a workflow.
        
        Args:
            workflow_id: Workflow ID to delete
            
        Returns:
            True if successful
        """
        return self.storage.delete_workflow(workflow_id)

    # ==========================================================
    # CLEANUP & CONSOLIDATION
    # ==========================================================

    def cleanup_memories(self, max_memories: Optional[int] = None) -> dict:
        """
        Clean up low-value memories when storage limit is reached.
        Prioritizes consolidation over deletion.
        
        Args:
            max_memories: Maximum memories to keep (defaults to MAX_MEMORIES)
            
        Returns:
            Dict with cleanup statistics
        """
        if max_memories is None:
            max_memories = MAX_MEMORIES

        current_count = self.storage.count_memories()
        
        if current_count <= max_memories:
            return {
                "cleaned": 0,
                "consolidated": 0,
                "deleted": 0,
                "reason": "Storage limit not reached"
            }

        # Get all memories sorted by value score
        all_memories = self.storage.get_all_memories(active_only=True)
        
        # Calculate value score: importance * access_count / age
        now = datetime.utcnow()
        scored = []
        
        for memory in all_memories:
            days_old = (now - memory.created_at).days + 1
            value_score = (memory.importance * memory.access_count) / days_old
            scored.append((memory, value_score))
        
        # Sort by value score ascending (lowest value first)
        scored.sort(key=lambda x: x[1])
        
        # Identify candidates for deletion (importance < 3, low access, old)
        to_delete = []
        for memory, score in scored:
            if (
                memory.importance < 3 and
                memory.access_count < 2 and
                (now - memory.last_accessed_at).days > 30
            ):
                to_delete.append(memory)
        
        # Delete low-value memories
        deleted_count = 0
        for memory in to_delete:
            if self.storage.delete_memory(memory.id):
                deleted_count += 1
        
        return {
            "cleaned": deleted_count,
            "consolidated": 0,
            "deleted": deleted_count,
            "reason": f"Removed {deleted_count} low-value memories"
        }

    def consolidate_similar_memories(self) -> dict:
        """
        Consolidate similar memories to reduce duplicates.
        Uses semantic similarity to find and merge related memories.
        
        Returns:
            Dict with consolidation statistics
        """
        all_memories = self.storage.get_all_memories(active_only=True)
        
        if len(all_memories) < 2:
            return {
                "consolidated": 0,
                "reason": "Not enough memories to consolidate"
            }

        consolidated_count = 0
        
        # Group by category
        by_category = {}
        for memory in all_memories:
            if memory.category not in by_category:
                by_category[memory.category] = []
            by_category[memory.category].append(memory)
        
        # Find similar memories within each category
        for category, memories in by_category.items():
            for i in range(len(memories)):
                for j in range(i + 1, len(memories)):
                    mem1 = memories[i]
                    mem2 = memories[j]
                    
                    if self._is_similar(mem1.content, mem2.content):
                        # Merge mem2 into mem1
                        self._merge_memory(mem1, mem2)
                        self.storage.delete_memory(mem2.id)
                        consolidated_count += 1
        
        return {
            "consolidated": consolidated_count,
            "reason": f"Consolidated {consolidated_count} similar memories"
        }


# Global memory manager instance
_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """
    Get the global memory manager instance.
    
    Returns:
        MemoryManager instance
    """
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager
