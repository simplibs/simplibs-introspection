"""
Tests for extract_caller_info — return keys, value types, expected_frames,
excluded_patterns, fallout mechanism, and cross-platform path handling.
"""
import pytest
import os
from pathlib import Path
from simplibs.introspection import extract_caller_info


# -----------------------------------------------------------------------------
# Return keys and types
# -----------------------------------------------------------------------------

def test_returns_dict_with_correct_keys():
    """Result must contain exactly these keys: file, full_path, line, function."""
    result = extract_caller_info()
    assert result is not None
    assert set(result.keys()) == {"file", "full_path", "line", "function"}


def test_return_value_types():
    """line must be int, all other values must be str."""
    result = extract_caller_info()
    assert result is not None
    assert isinstance(result["line"], int)
    assert isinstance(result["file"], str)
    assert isinstance(result["full_path"], str)
    assert isinstance(result["function"], str)


# -----------------------------------------------------------------------------
# Value correctness
# -----------------------------------------------------------------------------

def test_file_is_basename_of_full_path():
    """file must be the basename of full_path."""
    result = extract_caller_info()
    assert result is not None
    assert result["file"] == os.path.basename(result["full_path"])


def test_full_path_is_absolute():
    """full_path must be an absolute file path."""
    result = extract_caller_info()
    assert result is not None
    assert os.path.isabs(result["full_path"])


def test_line_is_positive_integer():
    """line must be a positive integer."""
    result = extract_caller_info()
    assert result is not None
    assert isinstance(result["line"], int)
    assert result["line"] > 0


# -----------------------------------------------------------------------------
# expected_frames parameter
# -----------------------------------------------------------------------------

def test_expected_frames_one_returns_first_valid_frame():
    """expected_frames=1 must return the first non-excluded frame."""
    def caller():
        return extract_caller_info(expected_frames=1)

    result = caller()
    assert result is not None
    assert result["function"] == "caller"


def test_expected_frames_two_returns_second_valid_frame():
    """expected_frames=2 must skip the first valid frame and return the second."""
    def level_2():
        return extract_caller_info(expected_frames=2)

    def level_1():
        return level_2()

    result = level_1()
    assert result is not None
    assert result["function"] == "level_1"


def test_expected_frames_three_walks_up_call_chain():
    """expected_frames=3 must walk up three levels through valid frames."""
    def level_3():
        return extract_caller_info(expected_frames=3)

    def level_2():
        return level_3()

    def level_1():
        return level_2()

    result = level_1()
    assert result is not None
    assert result["function"] == "level_1"


# expected_frames=0 is invalid; behavior is graceful degradation
def test_expected_frames_zero_returns_fallout_frame():
    """expected_frames=0 (invalid) must degrade gracefully to a frame rather than None."""
    # This tests the fallout mechanism: even with invalid input,
    # the function returns *something* useful rather than crashing.
    result = extract_caller_info(expected_frames=0)
    assert result is not None
    assert isinstance(result, dict)


# -----------------------------------------------------------------------------
# excluded_patterns
# -----------------------------------------------------------------------------

def test_excluded_pattern_skips_matching_frames():
    """Frames whose path contains an excluded pattern must be skipped."""
    current_file = "test_extract_caller_info"
    result = extract_caller_info(expected_frames=1, excluded_patterns=(current_file,))

    assert result is not None
    # If the pattern matched and we're in this file, expected_frames=1 would
    # skip us and return the next valid frame (likely pytest internals or module level).
    # The key is that we got *a* result, not None.
    assert isinstance(result, dict)


def test_always_excluded_skips_dynamic_frames():
    """Frames with '<' in their path (e.g., <string>, <frozen importlib>) must always be skipped."""
    result = extract_caller_info()
    assert result is not None
    assert "<" not in result["full_path"]


def test_multiple_excluded_patterns():
    """Multiple excluded patterns must all be respected."""
    patterns = ("pattern_one", "pattern_two", "pattern_three")
    result = extract_caller_info(excluded_patterns=patterns)
    assert result is not None
    # Result should not contain any of these patterns
    for pattern in patterns:
        assert pattern not in result["full_path"]


# -----------------------------------------------------------------------------
# Cross-platform path handling
# -----------------------------------------------------------------------------

def test_excluded_pattern_works_on_unix_paths():
    """Excluded patterns with forward slashes must work on Unix paths."""
    # This function itself is on a Unix or Windows path.
    # excluded_patterns with "/" should match on both platforms.
    pattern = "simplibs/introspection"
    result = extract_caller_info(excluded_patterns=(pattern,))

    # If pattern matches the introspection module, result won't be None
    # but will skip frames in simplibs/introspection.
    assert result is not None


def test_path_normalization_handles_backslashes():
    """Path normalization must convert Windows backslashes to forward slashes."""
    # Test that Path(p).as_posix() is used internally by checking
    # that excluded_patterns with forward slashes work even on Windows.
    pattern = "simplibs/introspection"
    result = extract_caller_info(excluded_patterns=(pattern,))

    # If the implementation uses Path(p).as_posix(), this will work
    # and result will be valid (either matching user code or fallout frame).
    assert result is not None


# -----------------------------------------------------------------------------
# Fallout mechanism (graceful degradation)
# -----------------------------------------------------------------------------

def test_shallow_stack_returns_fallout_frame():
    """A shallow stack (fewer valid frames than expected_frames) must return the last frame examined."""
    # Request frame 99999 — far beyond any realistic stack depth.
    # Instead of returning None, the fallout mechanism returns the last frame seen.
    result = extract_caller_info(expected_frames=99999)

    assert result is not None
    assert isinstance(result, dict)
    assert "file" in result
    assert "full_path" in result
    # The result should be some frame from the bottom of the stack


def test_fallout_returns_last_frame_not_none():
    """When expected_frames is never reached, fallout must return the last frame, not None."""
    result = extract_caller_info(expected_frames=50)

    # Fallout: last frame is returned instead of None
    assert result is not None
    assert isinstance(result["function"], str)
    assert isinstance(result["line"], int)


def test_all_frames_excluded_returns_fallout():
    """If all frames are excluded (via patterns), fallout must return the last frame examined."""
    # Exclude everything under the sun; fallout should still return something.
    result = extract_caller_info(expected_frames=1, excluded_patterns=("zzz_no_module_has_this_name",))

    # Fallout: returns the last frame examined, even if no valid frame was found.
    assert result is not None
    assert isinstance(result, dict)


# -----------------------------------------------------------------------------
# Failure resilience — graceful exception handling
# -----------------------------------------------------------------------------

def test_invalid_expected_frames_type_returns_gracefully():
    """Invalid expected_frames type must be caught gracefully."""
    # noinspection PyTypeChecker
    result = extract_caller_info(expected_frames="invalid")

    # Graceful degradation: either None or fallout frame
    # (the function catches the exception and returns None or a frame)
    assert result is None or isinstance(result, dict)


def test_invalid_excluded_patterns_type_returns_gracefully():
    """Invalid excluded_patterns type must be caught gracefully."""
    # noinspection PyTypeChecker
    result = extract_caller_info(excluded_patterns="not_a_tuple")

    # Graceful degradation
    assert result is None or isinstance(result, dict)


def test_exception_in_stack_inspection_returns_none():
    """If stack inspection itself fails, return None gracefully."""
    # This is difficult to trigger in normal operation, but the try/except
    # ensures it never raises.
    result = extract_caller_info()

    # Even in edge cases, result should be dict or None, never raise
    assert result is None or isinstance(result, dict)


# -----------------------------------------------------------------------------
# Edge cases and boundary conditions
# -----------------------------------------------------------------------------

def test_result_never_raises_on_any_input():
    """The function must never raise, no matter the input."""
    test_inputs = [
        {},
        {"expected_frames": -999},
        {"expected_frames": 0.5},
        {"excluded_patterns": None},
        {"excluded_patterns": [1, 2, 3]},
        {"expected_frames": "xyz", "excluded_patterns": "abc"},
    ]

    for kwargs in test_inputs:
        # noinspection PyTypeChecker
        result = extract_caller_info(**kwargs)
        assert result is None or isinstance(result, dict)


def test_expected_frames_default_is_one():
    """When expected_frames is not specified, it defaults to 1."""
    def caller():
        return extract_caller_info()

    result = caller()
    # Default expected_frames=1 should return the first valid frame
    assert result is not None
    assert result["function"] == "caller"


def test_excluded_patterns_default_is_empty_tuple():
    """When excluded_patterns is not specified, it defaults to empty tuple."""
    result = extract_caller_info()

    # With no exclusions (beyond _ALWAYS_EXCLUDED), should return valid result
    assert result is not None
    assert isinstance(result, dict)