import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
import json

from memory.models import Memory, Workflow, MemoryType, MemoryCategory, WorkflowStep
from config.settings import BASE_DIR


class MemoryStorage:
    """
    Storage interface for memories and workflows.
    Uses SQLite for structured data and stores embeddings as JSON.
    """

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize storage.
        
        Args:
            db_path: Path to SQLite database. Defaults to BASE_DIR/memory.db
        """
        if db_path is None:
            db_path = BASE_DIR / "memory.db"
        
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Memories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                memory_type TEXT NOT NULL,
                category TEXT NOT NULL,
                importance INTEGER NOT NULL,
                confidence REAL NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_accessed_at TEXT NOT NULL,
                access_count INTEGER NOT NULL,
                source TEXT NOT NULL,
                embedding TEXT,
                is_active BOOLEAN NOT NULL DEFAULT 1
            )
        """)

        # Workflows table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                trigger TEXT NOT NULL,
                steps TEXT NOT NULL,
                observations INTEGER NOT NULL,
                confidence REAL NOT NULL,
                success_count INTEGER NOT NULL,
                failure_count INTEGER NOT NULL,
                last_used TEXT,
                created_at TEXT NOT NULL,
                is_active BOOLEAN NOT NULL DEFAULT 1
            )
        """)

        # Indexes for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_type 
            ON memories(memory_type)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_category 
            ON memories(category)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_importance 
            ON memories(importance)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_active 
            ON memories(is_active)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_workflows_active 
            ON workflows(is_active)
        """)

        conn.commit()
        conn.close()

    def store_memory(self, memory: Memory) -> bool:
        """
        Store a memory in the database.
        
        Args:
            memory: Memory object to store
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO memories 
                (id, content, memory_type, category, importance, confidence,
                 created_at, updated_at, last_accessed_at, access_count, source, embedding, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                memory.id,
                memory.content,
                memory.memory_type.value,
                memory.category.value,
                memory.importance,
                memory.confidence,
                memory.created_at.isoformat(),
                memory.updated_at.isoformat(),
                memory.last_accessed_at.isoformat(),
                memory.access_count,
                memory.source,
                json.dumps(memory.embedding) if memory.embedding else None,
                memory.is_active
            ))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error storing memory: {e}")
            return False

    def get_memory(self, memory_id: str) -> Optional[Memory]:
        """
        Retrieve a memory by ID.
        
        Args:
            memory_id: Memory ID
            
        Returns:
            Memory object or None if not found
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, content, memory_type, category, importance, confidence,
                       created_at, updated_at, last_accessed_at, access_count, source, embedding, is_active
                FROM memories WHERE id = ? AND is_active = 1
            """, (memory_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                return Memory(
                    id=row[0],
                    content=row[1],
                    memory_type=MemoryType(row[2]),
                    category=MemoryCategory(row[3]),
                    importance=row[4],
                    confidence=row[5],
                    created_at=datetime.fromisoformat(row[6]),
                    updated_at=datetime.fromisoformat(row[7]),
                    last_accessed_at=datetime.fromisoformat(row[8]),
                    access_count=row[9],
                    source=row[10],
                    embedding=json.loads(row[11]) if row[11] else None,
                    is_active=bool(row[12]),
                )
            return None
        except Exception as e:
            print(f"Error retrieving memory: {e}")
            return None

    def update_memory(self, memory: Memory) -> bool:
        """
        Update an existing memory.
        
        Args:
            memory: Memory object with updated fields
            
        Returns:
            True if successful, False otherwise
        """
        memory.updated_at = datetime.utcnow()
        return self.store_memory(memory)

    def delete_memory(self, memory_id: str) -> bool:
        """
        Soft delete a memory (set is_active = False).
        
        Args:
            memory_id: Memory ID to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE memories SET is_active = 0 WHERE id = ?
            """, (memory_id,))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error deleting memory: {e}")
            return False

    def search_memories(
        self,
        query: Optional[str] = None,
        memory_type: Optional[MemoryType] = None,
        category: Optional[MemoryCategory] = None,
        min_importance: int = 0,
        limit: int = 10
    ) -> List[Memory]:
        """
        Search memories with optional filters.
        
        Args:
            query: Optional text query (for semantic search)
            memory_type: Filter by memory type
            category: Filter by category
            min_importance: Minimum importance score
            limit: Maximum results to return
            
        Returns:
            List of matching memories
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Build query with filters
            conditions = ["is_active = 1"]
            params = []

            if memory_type:
                conditions.append("memory_type = ?")
                params.append(memory_type.value)

            if category:
                conditions.append("category = ?")
                params.append(category.value)

            if min_importance > 0:
                conditions.append("importance >= ?")
                params.append(min_importance)

            where_clause = " AND ".join(conditions)

            sql = f"""
                SELECT id, content, memory_type, category, importance, confidence,
                       created_at, updated_at, last_accessed_at, access_count, source, embedding, is_active
                FROM memories WHERE {where_clause}
                ORDER BY importance DESC, last_accessed_at DESC
                LIMIT ?
            """
            params.append(limit)

            cursor.execute(sql, params)
            rows = cursor.fetchall()
            conn.close()

            memories = []
            for row in rows:
                memories.append(Memory(
                    id=row[0],
                    content=row[1],
                    memory_type=MemoryType(row[2]),
                    category=MemoryCategory(row[3]),
                    importance=row[4],
                    confidence=row[5],
                    created_at=datetime.fromisoformat(row[6]),
                    updated_at=datetime.fromisoformat(row[7]),
                    last_accessed_at=datetime.fromisoformat(row[8]),
                    access_count=row[9],
                    source=row[10],
                    embedding=json.loads(row[11]) if row[11] else None,
                    is_active=bool(row[12]),
                ))

            return memories
        except Exception as e:
            print(f"Error searching memories: {e}")
            return []

    def get_all_memories(self, active_only: bool = True) -> List[Memory]:
        """
        Get all memories.
        
        Args:
            active_only: Only return active memories
            
        Returns:
            List of all memories
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if active_only:
                cursor.execute("""
                    SELECT id, content, memory_type, category, importance, confidence,
                           created_at, updated_at, last_accessed_at, access_count, source, embedding, is_active
                    FROM memories WHERE is_active = 1
                    ORDER BY importance DESC, last_accessed_at DESC
                """)
            else:
                cursor.execute("""
                    SELECT id, content, memory_type, category, importance, confidence,
                           created_at, updated_at, last_accessed_at, access_count, source, embedding, is_active
                    FROM memories ORDER BY importance DESC, last_accessed_at DESC
                """)

            rows = cursor.fetchall()
            conn.close()

            memories = []
            for row in rows:
                memories.append(Memory(
                    id=row[0],
                    content=row[1],
                    memory_type=MemoryType(row[2]),
                    category=MemoryCategory(row[3]),
                    importance=row[4],
                    confidence=row[5],
                    created_at=datetime.fromisoformat(row[6]),
                    updated_at=datetime.fromisoformat(row[7]),
                    last_accessed_at=datetime.fromisoformat(row[8]),
                    access_count=row[9],
                    source=row[10],
                    embedding=json.loads(row[11]) if row[11] else None,
                    is_active=bool(row[12]),
                ))

            return memories
        except Exception as e:
            print(f"Error getting all memories: {e}")
            return []

    def count_memories(self, active_only: bool = True) -> int:
        """
        Count total memories.
        
        Args:
            active_only: Only count active memories
            
        Returns:
            Number of memories
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if active_only:
                cursor.execute("SELECT COUNT(*) FROM memories WHERE is_active = 1")
            else:
                cursor.execute("SELECT COUNT(*) FROM memories")

            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception as e:
            print(f"Error counting memories: {e}")
            return 0

    # ==========================================================
    # WORKFLOW STORAGE
    # ==========================================================

    def store_workflow(self, workflow: Workflow) -> bool:
        """
        Store a workflow in the database.
        
        Args:
            workflow: Workflow object to store
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            steps_json = json.dumps([
                {
                    "tool_name": step.tool_name,
                    "arguments": step.arguments,
                    "description": step.description,
                }
                for step in workflow.steps
            ])

            cursor.execute("""
                INSERT OR REPLACE INTO workflows 
                (id, name, trigger, steps, observations, confidence,
                 success_count, failure_count, last_used, created_at, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                workflow.id,
                workflow.name,
                workflow.trigger,
                steps_json,
                workflow.observations,
                workflow.confidence,
                workflow.success_count,
                workflow.failure_count,
                workflow.last_used.isoformat() if workflow.last_used else None,
                workflow.created_at.isoformat(),
                workflow.is_active
            ))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error storing workflow: {e}")
            return False

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """
        Retrieve a workflow by ID.
        
        Args:
            workflow_id: Workflow ID
            
        Returns:
            Workflow object or None if not found
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, name, trigger, steps, observations, confidence,
                       success_count, failure_count, last_used, created_at, is_active
                FROM workflows WHERE id = ? AND is_active = 1
            """, (workflow_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                steps_data = json.loads(row[3])
                steps = [
                    WorkflowStep(
                        tool_name=step["tool_name"],
                        arguments=step["arguments"],
                        description=step.get("description", ""),
                    )
                    for step in steps_data
                ]

                return Workflow(
                    id=row[0],
                    name=row[1],
                    trigger=row[2],
                    steps=steps,
                    observations=row[4],
                    confidence=row[5],
                    success_count=row[6],
                    failure_count=row[7],
                    last_used=datetime.fromisoformat(row[8]) if row[8] else None,
                    created_at=datetime.fromisoformat(row[9]),
                    is_active=bool(row[10]),
                )
            return None
        except Exception as e:
            print(f"Error retrieving workflow: {e}")
            return None

    def get_all_workflows(self, active_only: bool = True) -> List[Workflow]:
        """
        Get all workflows.
        
        Args:
            active_only: Only return active workflows
            
        Returns:
            List of all workflows
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if active_only:
                cursor.execute("""
                    SELECT id, name, trigger, steps, observations, confidence,
                           success_count, failure_count, last_used, created_at, is_active
                    FROM workflows WHERE is_active = 1
                    ORDER BY confidence DESC, observations DESC
                """)
            else:
                cursor.execute("""
                    SELECT id, name, trigger, steps, observations, confidence,
                           success_count, failure_count, last_used, created_at, is_active
                    FROM workflows ORDER BY confidence DESC, observations DESC
                """)

            rows = cursor.fetchall()
            conn.close()

            workflows = []
            for row in rows:
                steps_data = json.loads(row[3])
                steps = [
                    WorkflowStep(
                        tool_name=step["tool_name"],
                        arguments=step["arguments"],
                        description=step.get("description", ""),
                    )
                    for step in steps_data
                ]

                workflows.append(Workflow(
                    id=row[0],
                    name=row[1],
                    trigger=row[2],
                    steps=steps,
                    observations=row[4],
                    confidence=row[5],
                    success_count=row[6],
                    failure_count=row[7],
                    last_used=datetime.fromisoformat(row[8]) if row[8] else None,
                    created_at=datetime.fromisoformat(row[9]),
                    is_active=bool(row[10]),
                ))

            return workflows
        except Exception as e:
            print(f"Error getting all workflows: {e}")
            return []

    def update_workflow(self, workflow: Workflow) -> bool:
        """
        Update an existing workflow.
        
        Args:
            workflow: Workflow object with updated fields
            
        Returns:
            True if successful, False otherwise
        """
        return self.store_workflow(workflow)

    def delete_workflow(self, workflow_id: str) -> bool:
        """
        Soft delete a workflow (set is_active = False).
        
        Args:
            workflow_id: Workflow ID to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE workflows SET is_active = 0 WHERE id = ?
            """, (workflow_id,))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error deleting workflow: {e}")
            return False
