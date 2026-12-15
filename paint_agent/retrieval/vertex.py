"""Adapter construction that preserves existing ADK Vertex Search configuration."""
from .adapters import VertexSearchAdapter


def build_vertex_adapter(tool, *, timeout_seconds=8.0, retries=1):
    """Wrap an injected SDK-configured Vertex Search callable.

    ADK versions expose different invocation/response APIs. Normalize an
    authorized response fixture to product mappings before supplying the tool.
    """
    if tool is None:
        raise ValueError("A configured Vertex AI Search tool is required")

    def invoke(query, limit):
        return tool(query=query, page_size=limit)

    return VertexSearchAdapter(invoke, timeout_seconds=timeout_seconds, retries=retries)
