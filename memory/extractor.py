import json
from typing import List, Dict, Optional
from datetime import datetime

from memory.models import Memory, MemoryCandidate, MemoryType, MemoryCategory
from memory.prompts import MEMORY_EXTRACTION_PROMPT
from brain.model import ask_assistant
from config.settings import MEMORY_DEBUG_MODE


class MemoryExtractor:
    """
    Extracts candidate memories from conversations.
    Uses the model to identify important information worth remembering.
    """

    def __init__(self):
        """Initialize memory extractor."""
        pass

    def extract_from_conversation(
        self,
        conversation: List[Dict],
        tool_results: Optional[List[Dict]] = None
    ) -> List[MemoryCandidate]:
        """
        Extract candidate memories from a conversation.
        
        Args:
            conversation: List of message dicts with 'role' and 'content'
            tool_results: Optional list of tool execution results
            
        Returns:
            List of memory candidates
        """
        # Format conversation for the model
        conversation_text = self._format_conversation(conversation, tool_results)

        # Build prompt
        prompt = MEMORY_EXTRACTION_PROMPT.format(conversation=conversation_text)

        # Ask model to identify candidates
        try:
            response = ask_assistant([
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Analyze this conversation and extract memories."}
            ])

            # Parse JSON response
            candidates = self._parse_extraction_response(response)

            if MEMORY_DEBUG_MODE and candidates:
                print(f"[Memory Extractor] Found {len(candidates)} candidate memories")
                for candidate in candidates:
                    print(f"  - {candidate.content[:50]}... (importance: {candidate.importance})")

            return candidates

        except Exception as e:
            print(f"[Memory Extractor] Error extracting memories: {e}")
            return []

    def _format_conversation(
        self,
        conversation: List[Dict],
        tool_results: Optional[List[Dict]] = None
    ) -> str:
        """
        Format conversation as text for the model.
        
        Args:
            conversation: List of message dicts
            tool_results: Optional tool results
            
        Returns:
            Formatted conversation text
        """
        lines = []
        
        for msg in conversation:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            
            if role == "user":
                lines.append(f"User: {content}")
            elif role == "assistant":
                lines.append(f"Assistant: {content}")
            elif role == "tool":
                lines.append(f"Tool Result: {content[:200]}...")  # Truncate tool results

        if tool_results:
            lines.append("\nTool Results:")
            for result in tool_results:
                lines.append(f"- {str(result)[:200]}...")

        return "\n".join(lines)

    def _parse_extraction_response(self, response: str) -> List[MemoryCandidate]:
        """
        Parse the model's JSON response into MemoryCandidate objects.
        
        Args:
            response: JSON string from model
            
        Returns:
            List of MemoryCandidate objects
        """
        try:
            # Extract JSON from response (model might wrap it in markdown)
            response = response.strip()
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()

            data = json.loads(response)
            candidates_data = data.get("candidates", [])

            candidates = []
            for candidate_data in candidates_data:
                try:
                    candidate = MemoryCandidate(
                        content=candidate_data.get("content", ""),
                        memory_type=MemoryType(candidate_data.get("memory_type", "semantic")),
                        category=MemoryCategory(candidate_data.get("category", "fact")),
                        importance=candidate_data.get("importance", 3),
                        confidence=candidate_data.get("confidence", 1.0),
                        reason=candidate_data.get("reason", ""),
                        source="conversation"
                    )
                    candidates.append(candidate)
                except (ValueError, KeyError) as e:
                    print(f"[Memory Extractor] Error parsing candidate: {e}")
                    continue

            return candidates

        except json.JSONDecodeError as e:
            print(f"[Memory Extractor] JSON decode error: {e}")
            return []
        except Exception as e:
            print(f"[Memory Extractor] Parse error: {e}")
            return []

    def candidate_to_memory(self, candidate: MemoryCandidate) -> Memory:
        """
        Convert a MemoryCandidate to a Memory for storage.
        
        Args:
            candidate: MemoryCandidate object
            
        Returns:
            Memory object
        """
        return Memory(
            content=candidate.content,
            memory_type=candidate.memory_type,
            category=candidate.category,
            importance=candidate.importance,
            confidence=candidate.confidence,
            source=candidate.source,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            last_accessed_at=datetime.utcnow(),
        )
