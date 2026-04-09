from .stack_frames import extract_caller_info


__all__ = ["extract_caller_info"]


_DESIGN_NOTES = """
# simplibs/introspection

## Contents
Diagnostic and structural inspection tools for the simplibs ecosystem.
Focuses on safe, non-crashing introspection of the runtime environment.

| Name                  | Category | Description                               |
|-----------------------|----------|-------------------------------------------|
| `extract_caller_info` | frames   | Diagnostic info about the call stack.     |
"""