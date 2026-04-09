# Changelog

All notable changes to `simplibs-introspection` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-04-09

### Added
- `extract_caller_info` — safe utility for walking the call stack and retrieving diagnostic information.
- New internal structure under the `stack_frames` namespace for better clarity and future growth.
- Defensive execution pattern — the library is designed never to raise exceptions during introspection.
- Automatic filtering of Python's dynamic frames (e.g., `<string>`, `<frozen importlib>`).
- Comprehensive test suite covering frame skipping, pattern exclusion, and graceful degradation.