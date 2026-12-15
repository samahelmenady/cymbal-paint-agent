"""Product retrieval adapters and contracts."""
from .contracts import ProductRecord, RetrievalResult
from .adapters import MockRetrievalAdapter, VertexSearchAdapter
from .local_catalog import LocalCatalogAdapter, load_local_catalog
from .offline import OfflineCatalogAdapter, load_synthetic_catalog
from .vertex import build_vertex_adapter

__all__ = ["ProductRecord", "RetrievalResult", "MockRetrievalAdapter", "VertexSearchAdapter",
           "LocalCatalogAdapter", "load_local_catalog",
           "OfflineCatalogAdapter", "load_synthetic_catalog", "build_vertex_adapter"]
