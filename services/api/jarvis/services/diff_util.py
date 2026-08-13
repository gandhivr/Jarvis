import difflib

def generate_diff(original: str, modified: str, filename: str = "file") -> str:
    """Generate a unified diff between two strings.
    
    Returns a unified diff format string, or an empty string if there are no differences.
    """
    orig_lines = original.splitlines(keepends=True)
    mod_lines = modified.splitlines(keepends=True)
    
    diff = list(difflib.unified_diff(
        orig_lines,
        mod_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
        lineterm=""
    ))
    return "\n".join(diff)
