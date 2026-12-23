# ==========================================================
# MEMORY EXTRACTION PROMPT
# ==========================================================

MEMORY_EXTRACTION_PROMPT = """
You are a memory evaluator for JARVIS, a personal AI assistant.

Your job is to analyze a conversation and identify information worth remembering long-term.

IMPORTANT PRINCIPLES:
- Do NOT store trivial conversation or temporary context
- Only store information that will be useful in FUTURE conversations
- High-quality memory is more important than maximum memory
- Be conservative - if in doubt, do NOT store
- DO store recurring habits, routines, and common activities - things the
  user does regularly (work patterns, projects, hobbies, tools they use)
  are valuable for personalizing future help

MEMORY TYPES:
- semantic: Facts, preferences, knowledge, stable information
- episodic: Important events, significant experiences
- procedural: Workflows, procedures (handled separately)

MEMORY CATEGORIES:
- preference: User preferences, communication style
- personal: Personal facts about the user
- project: Project decisions, architecture choices
- goal: Long-term goals or objectives
- fact: Stable facts worth remembering
- decision: Important decisions made
- event: Significant events worth recording
- configuration: Configuration choices

IMPORTANCE SCORING (0-5):
0 = never store (trivial, temporary)
1 = very low value (probably not useful later)
2 = low value (might be useful but unlikely)
3 = potentially useful (could be relevant)
4 = important (likely useful in future conversations)
5 = definitely worth remembering (critical, high-value)

CONFIDENCE SCORING (0.0-1.0):
How confident are you that this information is accurate and stable?
0.0 = very uncertain
1.0 = completely certain

EXAMPLES OF WHAT TO STORE (importance 4-5):
- "User prefers concise responses rather than long explanations"
- "User is building a personal JARVIS AI assistant in Python"
- "User wants JARVIS to use natural language rather than commands"
- "User's name is Caleb"
- "Project uses Ollama with Qwen3:8B model"
- "User decided to keep Gmail tool-calling system"
- "User runs a YouTube channel and checks video analytics regularly"
- "User typically works on coding projects in the evening"
- "User is learning to build personal AI assistants"

EXAMPLES OF WHAT NOT TO STORE (importance 0-2):
- "User asked what the weather is today"
- "User said they need to finish something tonight"
- "User asked to check their inbox"
- "User said thanks"
- "User asked a one-off question about a specific topic"

ANALYZE THE FOLLOWING CONVERSATION:

{conversation}

Return a JSON object with this format:
{{
    "candidates": [
        {{
            "content": "concise representation of the information",
            "memory_type": "semantic|episodic|procedural",
            "category": "preference|personal|project|goal|fact|decision|event|configuration",
            "importance": 0-5,
            "confidence": 0.0-1.0,
            "reason": "brief explanation of why this should be remembered"
        }}
    ]
}}

If nothing is worth remembering, return an empty candidates array.
"""


# ==========================================================
# MEMORY CONSOLIDATION PROMPT
# ==========================================================

MEMORY_CONSOLIDATION_PROMPT = """
You are a memory consolidator for JARVIS.

Your job is to merge similar or related memories into a single, more comprehensive memory.

ANALYZE THESE MEMORIES:

{memories}

If they are similar or related, merge them into a single memory that captures all important information.
If they are unrelated, return them unchanged.

Return a JSON object with this format:
{{
    "consolidated": [
        {{
            "content": "merged or original content",
            "memory_type": "semantic|episodic|procedural",
            "category": "preference|personal|project|goal|fact|decision|event|configuration",
            "importance": 0-5,
            "confidence": 0.0-1.0
        }}
    ]
}}
"""


# ==========================================================
# WORKFLOW EXTRACTION PROMPT
# ==========================================================

WORKFLOW_EXTRACTION_PROMPT = """
You are a workflow analyzer for JARVIS.

Your job is to identify repeated patterns of tool usage that could become learned workflows.

ANALYZE THIS TOOL SEQUENCE:

{tool_sequence}

Determine if this represents a reusable workflow.

If yes, provide:
- name: Short descriptive name
- trigger: When this workflow should be applied
- steps: The tool sequence with descriptions

Return a JSON object with this format:
{{
    "is_workflow": true/false,
    "name": "workflow name if applicable",
    "trigger": "when to apply this workflow",
    "steps": [
        {{
            "tool_name": "tool name",
            "arguments": {{}},
            "description": "what this step does"
        }}
    ]
}}

If not a workflow, set is_workflow to false and leave other fields empty.
"""
