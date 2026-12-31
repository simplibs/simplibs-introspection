"""
DISCONTINUED: standalone experimental project, no longer actively developed.
"""
from .stack_frames import extract_caller_info


__all__ = ["extract_caller_info"]


_DESIGN_NOTES = """
# simplibs/introspection

## Contents
Standalone experimental diagnostic tools. Active development has ended.
Focuses on safe, non-crashing introspection of the runtime environment.

| Name                  | Category | Description                               |
|-----------------------|----------|-------------------------------------------|
| `extract_caller_info` | frames   | Diagnostic info about the call stack.     |
"""