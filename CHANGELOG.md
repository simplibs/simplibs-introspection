# Changelog

All notable changes to `simplibs-introspection` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.1] - 2026-12-31

Final release. Active development has ended.

### Changed
- README, package metadata and internal notes now state that this is a standalone
  experimental project outside the current `simplibs` catalogue.
- Build requirement raised to `setuptools>=77.0`, needed for the `license = "MIT"` form.
- No functional changes to `extract_caller_info()`.

### Documentation
- Added a note on frame counting: `expected_frames=1` returns the function
  containing the call when called directly from user code.

---

## [0.2.0] - 2026-04-12

### Changed

- **BREAKING**: `extract_caller_info()` parameter renamed from `skip_frames` to `expected_frames`.
  - Old behavior: `skip_frames=N` meant "skip N frames and return the next one" (position-based).
  - New behavior: `expected_frames=N` means "return the Nth valid (non-excluded) frame" (count-based).
  - This change makes the function robust to internal library frames that may sit between the caller and user code.

- **BREAKING**: Frame selection is now **content-based filtering** instead of fixed offset indexing.
  - Frames are now filtered (excluded/included) first, then counted.
  - `expected_frames=1` guarantees the first line of user code, regardless of how many internal frames exist above it.
  - Example: if your library has 3 internal helper frames, `expected_frames=1` still returns the first user frame (not frame 4).

### Added

- **Fallout mechanism**: When the stack is shallower than `expected_frames`, the function returns the last frame examined instead of `None`.
  - Ensures diagnostic information is always available, even in edge cases (REPL, shallow stacks, aggressive filtering).
  - Particularly useful in error reporting: you always get *some* context, not silence.

- **Cross-platform path normalization** via `Path().as_posix()`:
  - Excluded patterns now work consistently on Windows and Unix.
  - Pattern `"mylib/utils"` matches both `C:\project\mylib\utils\...` and `/home/user/mylib/utils/...`.
  - Eliminates platform-specific bugs in path matching.

- **Automatic library exclusion**: `_ALWAYS_EXCLUDED` now includes `"simplibs/introspection"`.
  - The library automatically hides its own frames.
  - Users no longer need to add `"simplibs/introspection"` to `excluded_patterns` manually.

- **Comprehensive design documentation** in `_DESIGN_NOTES`:
  - Explains the two-layer filtering strategy (always-excluded + user patterns).
  - Documents the fallout mechanism and why it matters for library diagnostics.
  - Details cross-platform normalization and why `Path().as_posix()` is necessary.

### Improved

- **Test coverage**: Added tests for the new `expected_frames` logic, cross-platform paths, fallout mechanism, and graceful degradation.
- **README**: Completely rewritten to explain the new algorithm, include practical examples, and prepare for future ecosystem growth.

---

## [0.1.0] - 2026-04-09

### Added

- `extract_caller_info()` — safe utility for walking the call stack and retrieving diagnostic information.
- Support for `skip_frames` parameter to skip N frames from the call site.
- Support for `excluded_patterns` parameter to filter out library internals by path matching.
- Automatic filtering of Python's dynamic frames (e.g., `<string>`, `<frozen importlib>`).
- Defensive execution pattern — the function is wrapped in `try/except Exception` and never raises.
- Comprehensive test suite covering frame skipping, pattern exclusion, and failure resilience.
- Initial `_DESIGN_NOTES` documenting the utility's purpose, fallback behavior, and defensive philosophy.
