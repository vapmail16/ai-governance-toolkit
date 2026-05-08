"""Adapter utilities for Chapter 3."""

from governance.adapters.mappings import (
    from_azure_tags_and_properties,
    from_sagemaker_model_package,
    from_vertex_labels,
    from_watsonx_facts,
    merge_inline_metadata_defaults,
)
from governance.adapters.resolver import resolve_metadata

__all__ = [
    "resolve_metadata",
    "from_watsonx_facts",
    "from_azure_tags_and_properties",
    "from_sagemaker_model_package",
    "from_vertex_labels",
    "merge_inline_metadata_defaults",
]
