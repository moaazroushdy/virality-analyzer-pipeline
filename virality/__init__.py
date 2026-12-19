"""Virality Analyzer Pipeline — one pipeline, five sources merged."""
from .pipeline import analyze, to_markdown, to_dashboard, score_video
__version__ = "1.0.0"
__all__ = ["analyze", "to_markdown", "to_dashboard", "score_video"]
