import inspect
import os
from pathlib import Path
from typing import Any

# Strings that are always excluded when searching for a relevant frame.
# "<" covers Python's dynamic frames such as <string>, <frozen importlib>, etc.
_ALWAYS_EXCLUDED = ("<", "simplibs/introspection")


# noinspection PyBroadException
def extract_caller_info(
    expected_frames: int = 1,
    excluded_patterns: tuple[str, ...] = (),
) -> dict[str, Any] | None:
    """
    Walks the call stack and returns info about the requested relevant frame.

    Args:
        expected_frames:    Which valid frame to return (1 = first non-excluded).
        excluded_patterns:  Strings that, if found in a file path, cause that
                            frame to be skipped (e.g., library internal paths).

    Returns:
        A dictionary with keys: file, full_path, line, function — or None on failure.
    """
    try:
        # 1. Load the stack (context=0 is a performance optimization)
        stack = inspect.stack(context=0)
        if not stack:
            return None

        # 2. Normalize all excluded patterns to POSIX paths for cross-platform compatibility
        excluded = set(Path(p).as_posix() for p in (_ALWAYS_EXCLUDED + excluded_patterns))

        # 3. Initialize loop variables
        final_frame = None
        valid_count = 0

        # 4. Walk the stack (starting from index 1 to skip this utility itself)
        for frame in stack[1:]:
            # 4.1 Keep track of the current frame as a fallback "safety net"
            final_frame = frame

            # 4.2 Normalize the frame path to POSIX for cross-platform matching
            normalized_path = Path(frame.filename).as_posix()

            # 4.3 Check if the frame's path is in the exclusion list
            if not any(p in normalized_path for p in excluded):

                # 4.4 Increment the counter of valid (non-excluded) frames
                valid_count += 1

                # 4.5 Check if we reached the requested frame number
                if valid_count == expected_frames:
                    break  # Target found

        # 5. Build and return the result dictionary
        if final_frame:
            return {
                "file": os.path.basename(final_frame.filename),
                "full_path": final_frame.filename,
                "line": final_frame.lineno,
                "function": final_frame.function,
            }

        return None

    except Exception:
        # Diagnostic utility must never cause a crash.
        # It degrades gracefully to None on any error.
        return None


_DESIGN_NOTES = """
# extract_caller_info

## Purpose
A diagnostic utility that identifies the origin of execution by walking the 
call stack and filtering out library internals and Python's dynamic frames.

Returns the first "valid" frame in user code — or the last examined frame 
as a fallback if no valid frame is found. This ensures the function always 
returns the most helpful diagnostic information available.

## Output Dictionary
```python
{
    "file":      "main.py",            # filename without path
    "full_path": "/app/main.py",       # absolute path (platform-native format)
    "line":      42,                   # line number (int)
    "function":  "validate_user",      # function name or "<module>"
}
```

## How It Works: The Single-Pass Algorithm

### 1. Filtering vs. Fixed Indexing
Unlike stack walking based on fixed offsets (e.g., `skip_frames + 1`),
this function uses **content-based filtering**:

- Each frame is checked against the exclusion list
- Only frames NOT in the blacklist increment the `valid_count`
- This ensures `expected_frames=1` ALWAYS returns the first line of user code,
  regardless of how many internal helper functions sit above it

Example:
```
Stack (bottom to top):
0  extract_caller_info        ← skipped (index 1 in loop)
1  library.helper()           ← excluded (in "simplibs/introspection")
2  library.validate()         ← excluded (in "simplibs/introspection")
3  user_code.py:main()        ← VALID (valid_count=1) → returned for expected_frames=1
4  user_code.py:wrapper()     ← VALID (valid_count=2) → returned for expected_frames=2

extract_caller_info(expected_frames=1)  # → Frame 3 (user's main)
extract_caller_info(expected_frames=2)  # → Frame 4 (caller of main)
```

### 2. Cross-Platform Path Normalization
Paths on Windows use backslashes (`\\`), while Unix uses forward slashes (`/`).
The string search `p in normalized_path` would fail across platforms without normalization:

**Without normalization:**
```
excluded_patterns = ("mylib/utils",)
frame.filename = "C:\\\\Users\\\\foo\\\\mylib\\\\utils\\\\helper.py"

p = "mylib/utils"
p in "C:\\\\Users\\\\foo\\\\mylib\\\\utils\\\\helper.py"
# → False ✗ (searched string contains "/" but path has "\\\\")
```

**With normalization (using `Path(p).as_posix()`):**
```
excluded = set(Path(p).as_posix() for p in ("mylib/utils",))
# → {"mylib/utils"}

normalized_path = Path(frame.filename).as_posix()
# → "C:/Users/foo/mylib/utils/helper.py"

"mylib/utils" in "C:/Users/foo/mylib/utils/helper.py"
# → True ✓
```

**Key detail:** `as_posix()` converts backslashes to forward slashes, making
matching consistent. It leaves non-path characters unchanged (like `<`, `@`, etc.).

### 3. The "Fallout" Mechanism (Safety Net)
The variable `final_frame` is updated in every iteration *before* the 
exclusion check:

```python
for frame in stack[1:]:
    final_frame = frame  # ← Always update, even if frame is excluded

    if not any(p in normalized_path for p in excluded):
        valid_count += 1
        if valid_count == expected_frames:
            break  # Target found → final_frame is the correct one
```

If the loop finds the target: `final_frame` is set to the correct frame,
loop breaks, function returns it.

If the loop exhausts the stack without reaching `expected_frames`:
- All frames were examined, `final_frame` is the last one (usually the entry point)
- Function returns `final_frame` as a fallback

**Why this matters for library diagnostics:**
When this function is used inside a library to report errors, the fallback
ensures that even if all non-excluded frames are exhausted, the last frame
examined (often the library's entry point) is still returned. This provides
valuable context: it shows *where* in the library stack the diagnostic was
invoked, even if the actual user code is not present (e.g., in REPL sessions
or when the library is called from C extensions).

Example:
```
Stack:
0  extract_caller_info()
1  library.error_handler()       ← excluded
2  library.validate()            ← excluded
3  library.process()             ← excluded
(stack exhausted, expected_frames=5 not reached)

final_frame = library.process (frame 3)
# Even though no valid user frame was found, returning frame 3 tells the
# developer: "The library last executed here when it encountered the error"
```

## Parameters

### `expected_frames` (int, default=1)
The ordinal position of the desired valid (non-excluded) frame.
- `1` = first user frame
- `2` = caller of the first user frame
- `3` = caller's caller, etc.

Useful for call-chain tracing through user code without library noise.

### `excluded_patterns` (tuple, default=())
Strings that, if found anywhere in a file path, cause that frame to be skipped.
Merged with `_ALWAYS_EXCLUDED` at runtime.

Typically contains the library's root path or identifier:
```python
excluded_patterns = ("mylib", "simplibs")
extract_caller_info(expected_frames=1, excluded_patterns=excluded_patterns)
```

## Why No Input Validation

This function is a **diagnostic utility** — its core rule is:
*it must never be the cause of a program crash.*

It would be paradoxical for a function designed for diagnostics to raise 
errors itself. For this reason, there is no explicit validation:
- No type checking on `expected_frames` or `excluded_patterns`
- No assertions or guards
- A global `try/except Exception` catches everything

The function degrades gracefully to `None` on any error (including bad input):
```python
extract_caller_info(expected_frames="hello")
# → TypeError caught → returns None
```

## Why There Is No Fallback Parameter

Fallback handling is the caller's responsibility. `None` as a return value 
on failure is sufficient — the caller can act on it:
```python
result = extract_caller_info(...) or MY_FALLBACK
```

The "fallout" mechanism (always returning the last frame examined, never `None`
due to shallow stack) is **not** configurable because it is a best-practice
default for diagnostics: provide *something* useful rather than silence.

## Performance Notes
- Single pass through stack ✓
- `context=0` avoids loading source code ✓
- Early `break` when target found ✓
- Path normalization via `Path().as_posix()` is O(n) where n = path length ✓
- No list comprehension filtering overhead ✓

## Notes
- Python's dynamic frames (paths containing `<`) are always excluded via `_ALWAYS_EXCLUDED`
- The library automatically excludes its own frames via the hardcoded 
  `"simplibs/introspection"` pattern
- This function has no external dependencies — it can be used anywhere
- The `line` value in the output dictionary is an `int`; all other values are `str`
- Return value is `None` only on exceptions during stack inspection, 
  not when the stack is shallow or filters are too aggressive
"""