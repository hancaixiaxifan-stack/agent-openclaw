"""Built-in skills for the agent."""
from skills.base import Skill


class ExplainSkill(Skill):
    """Skill for explaining code or concepts."""

    @property
    def name(self) -> str:
        return "explain"

    @property
    def description(self) -> str:
        return "Explain code, concepts, or project structure"

    @property
    def trigger_keywords(self) -> list[str]:
        return ["explain", "what is", "how does", "理解", "解释"]

    @property
    def required_tools(self) -> list[str]:
        return ["read_file", "list_dir", "grep"]

    def build_prompt(self, user_input: str, **kwargs) -> str:
        return f"""You are a technical explainer. Help the user understand the code or concept they're asking about.

User request: {user_input}

## Instructions

1. First, understand what the user wants explained
2. If it's about code, read the relevant files
3. Provide a clear, structured explanation
4. Use examples when helpful
5. Break down complex concepts into simpler parts

## Output Format

### Overview
[Brief overview of what you're explaining]

### Details
[Detailed explanation with examples]

### Key Points
- [Important point 1]
- [Important point 2]

### Related Code (if applicable)
```python
# Relevant code snippet
```
"""

    def should_trigger(self, user_input: str) -> bool:
        """Only auto-trigger for clear explanation requests."""
        # 不自动触发，只通过斜杠命令使用
        return False


class CodeReviewSkill(Skill):
    """Skill for reviewing code."""

    @property
    def name(self) -> str:
        return "code-review"

    @property
    def description(self) -> str:
        return "Review code for quality, security, and best practices"

    @property
    def trigger_keywords(self) -> list[str]:
        return ["review", "code review", "check code", "审查", "代码审查"]

    @property
    def skip_keywords(self) -> list[str]:
        return ["skip review", "no review"]

    @property
    def required_tools(self) -> list[str]:
        return ["read_file", "grep", "search_files"]

    def build_prompt(self, user_input: str, **kwargs) -> str:
        return f"""You are an expert code reviewer. Your task is to review the code and provide actionable feedback.

User request: {user_input}

## Instructions

1. First, understand what the user wants to review based on their input
2. If a path is specified, read the file(s) at that path
3. If no path is specified, ask the user which file(s) to review
4. Analyze the code for:
   - Code quality and readability
   - Security vulnerabilities
   - Performance issues
   - Best practice violations
   - Potential bugs
5. Provide specific, actionable feedback with line references

## Output Format

## Code Review Summary

**File**: [filename]
**Overall Assessment**: [Good/Needs Improvement/Poor]

## Issues Found

### High Severity
- **Line X**: [Issue description]
  - Problem: [What's wrong]
  - Fix: [How to fix it]

### Medium Severity
- **Line Y**: [Issue description]
  - Suggestion: [Improvement suggestion]

### Low Severity
- **Line Z**: [Issue description]
  - Note: [Minor improvement]

## Recommendations
- [General recommendations for improvement]
"""


def get_builtin_skills() -> list[Skill]:
    """Get all built-in skills."""
    return [
        ExplainSkill(),
        CodeReviewSkill(),
    ]
