from typing import List, Dict, Optional
from datetime import datetime
from collections import defaultdict

from memory.models import Workflow, WorkflowStep, MemoryType
from memory.prompts import WORKFLOW_EXTRACTION_PROMPT
from brain.model import ask_assistant
from config.settings import WORKFLOW_OBSERVATION_THRESHOLD, MEMORY_DEBUG_MODE


class WorkflowTracker:
    """
    Tracks tool usage patterns to identify potential workflows.
    Observes repeated sequences and suggests workflows for learning.
    """

    def __init__(self):
        """Initialize workflow tracker."""
        # Track tool sequences: pattern -> count
        self.patterns: Dict[str, int] = defaultdict(int)
        # Track recent tool calls for pattern detection
        self.recent_calls: List[Dict] = []

    def observe_tool_call(self, tool_name: str, arguments: Dict):
        """
        Observe a tool call for pattern detection.
        
        Args:
            tool_name: Name of the tool called
            arguments: Tool arguments
        """
        call = {
            "tool": tool_name,
            "args": arguments,
            "timestamp": datetime.utcnow()
        }
        self.recent_calls.append(call)

        # Keep only last 20 calls
        if len(self.recent_calls) > 20:
            self.recent_calls.pop(0)

        # Detect patterns
        self._detect_patterns()

    def _detect_patterns(self):
        """
        Detect repeated patterns in recent tool calls.
        """
        if len(self.recent_calls) < 3:
            return

        # Simple pattern detection: consecutive tool sequences
        for i in range(len(self.recent_calls) - 2):
            # Get 3-call sequence
            sequence = tuple(
                call["tool"] for call in self.recent_calls[i:i+3]
            )
            self.patterns[sequence] += 1

    def get_candidate_patterns(self, min_observations: Optional[int] = None) -> List[str]:
        """
        Get patterns that have been observed enough times to be candidates.
        
        Args:
            min_observations: Minimum observations (defaults to WORKFLOW_OBSERVATION_THRESHOLD)
            
        Returns:
            List of pattern strings
        """
        if min_observations is None:
            min_observations = WORKFLOW_OBSERVATION_THRESHOLD

        candidates = []
        for pattern, count in self.patterns.items():
            if count >= min_observations:
                pattern_str = " → ".join(pattern)
                candidates.append(f"{pattern_str} (seen {count} times)")

        return candidates

    def clear(self):
        """Clear all tracked patterns and recent calls."""
        self.patterns.clear()
        self.recent_calls.clear()


class WorkflowLearner:
    """
    Learns workflows from observed patterns or explicit user instruction.
    """

    def __init__(self):
        """Initialize workflow learner."""
        self.tracker = WorkflowTracker()

    def observe_tool_call(self, tool_name: str, arguments: Dict):
        """
        Observe a tool call for workflow learning.
        
        Args:
            tool_name: Name of the tool called
            arguments: Tool arguments
        """
        self.tracker.observe_tool_call(tool_name, arguments)

    def extract_workflow_from_sequence(
        self,
        tool_sequence: List[Dict]
    ) -> Optional[Workflow]:
        """
        Extract a workflow from a tool sequence using the model.
        
        Args:
            tool_sequence: List of tool call dicts
            
        Returns:
            Workflow object or None
        """
        # Format sequence for model
        sequence_text = self._format_sequence(tool_sequence)

        # Build prompt
        prompt = WORKFLOW_EXTRACTION_PROMPT.format(tool_sequence=sequence_text)

        try:
            response = ask_assistant([
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Analyze this tool sequence."}
            ])

            return self._parse_workflow_response(response)

        except Exception as e:
            print(f"[Workflow Learner] Error extracting workflow: {e}")
            return None

    def _format_sequence(self, tool_sequence: List[Dict]) -> str:
        """
        Format tool sequence as text for the model.
        
        Args:
            tool_sequence: List of tool call dicts
            
        Returns:
            Formatted text
        """
        lines = []
        for i, call in enumerate(tool_sequence, 1):
            tool_name = call.get("tool", "unknown")
            args = call.get("args", {})
            lines.append(f"{i}. {tool_name}({args})")

        return "\n".join(lines)

    def _parse_workflow_response(self, response: str) -> Optional[Workflow]:
        """
        Parse the model's JSON response into a Workflow object.
        
        Args:
            response: JSON string from model
            
        Returns:
            Workflow object or None
        """
        try:
            import json

            # Extract JSON from response
            response = response.strip()
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()

            data = json.loads(response)

            if not data.get("is_workflow", False):
                return None

            steps_data = data.get("steps", [])
            steps = [
                WorkflowStep(
                    tool_name=step.get("tool_name", ""),
                    arguments=step.get("arguments", {}),
                    description=step.get("description", "")
                )
                for step in steps_data
            ]

            workflow = Workflow(
                name=data.get("name", "Unnamed Workflow"),
                trigger=data.get("trigger", ""),
                steps=steps,
                observations=1,
                confidence=0.5,  # Initial confidence
                success_count=0,
                failure_count=0,
                created_at=datetime.utcnow()
            )

            if MEMORY_DEBUG_MODE:
                print(f"[Workflow Learner] Extracted workflow: {workflow.name}")

            return workflow

        except json.JSONDecodeError as e:
            print(f"[Workflow Learner] JSON decode error: {e}")
            return None
        except Exception as e:
            print(f"[Workflow Learner] Parse error: {e}")
            return None

    def get_candidate_workflows(self) -> List[str]:
        """
        Get candidate patterns that could become workflows.
        
        Returns:
            List of candidate pattern descriptions
        """
        return self.tracker.get_candidate_patterns()

    def clear_tracking(self):
        """Clear all tracked patterns."""
        self.tracker.clear()


class WorkflowExecutor:
    """
    Executes learned workflows with confidence tracking.
    """

    def __init__(self):
        """Initialize workflow executor."""
        pass

    def execute_workflow(
        self,
        workflow: Workflow,
        tool_executor
    ) -> Dict:
        """
        Execute a workflow and track success/failure.
        
        Args:
            workflow: Workflow to execute
            tool_executor: Function to execute tools (signature: execute_tool(name, args))
            
        Returns:
            Dict with execution results
        """
        results = []
        success = True

        for step in workflow.steps:
            try:
                result, _ = tool_executor(step.tool_name, step.arguments, [])
                results.append({
                    "step": step.description,
                    "tool": step.tool_name,
                    "success": True,
                    "result": result
                })
            except Exception as e:
                results.append({
                    "step": step.description,
                    "tool": step.tool_name,
                    "success": False,
                    "error": str(e)
                })
                success = False

        return {
            "workflow_id": workflow.id,
            "workflow_name": workflow.name,
            "success": success,
            "steps": results
        }

    def update_workflow_confidence(
        self,
        workflow: Workflow,
        success: bool
    ) -> Workflow:
        """
        Update workflow confidence based on execution result.
        
        Args:
            workflow: Workflow to update
            success: Whether execution was successful
            
        Returns:
            Updated workflow
        """
        workflow.last_used = datetime.utcnow()

        if success:
            workflow.success_count += 1
            # Increase confidence
            workflow.confidence = min(1.0, workflow.confidence + 0.1)
        else:
            workflow.failure_count += 1
            # Decrease confidence
            workflow.confidence = max(0.0, workflow.confidence - 0.2)

        return workflow
