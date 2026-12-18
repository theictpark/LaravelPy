"""ResourceCollection for transforming model collections."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from laravelpy_api_resources.json_resource import JsonResource


@dataclass
class ResourceCollection(JsonResource):
    """A collection of resources, similar to Laravel's ResourceCollection."""

    resources: List[JsonResource] = field(default_factory=list)
    resource_per_page: int = 15
    current_page: int = 1
    last_page: int = 1
    total: int = 0
    path: str = "/api"

    def __post_init__(self):
        # Initialize resources if resource is set
        if hasattr(self, "resource") and self.resource is not None:
            if hasattr(self.resource, "__iter__") and not isinstance(self.resource, str):
                self.resources = [JsonResource().set_resource(r) for r in list(self.resource)]
            else:
                self.resources = [JsonResource().set_resource(self.resource)]

    def to_array(self) -> Dict[str, Any]:
        """Convert the resource collection to an array."""
        data: Dict[str, Any] = {"data": []}

        for resource in self.resources:
            if resource.to_array():
                data["data"].append(resource.to_array())

        # Add meta pagination information
        meta: Dict[str, Any] = {
            "current_page": self.current_page,
            "last_page": self.last_page,
            "per_page": self.resource_per_page,
            "total": self.total,
            "from": (self.current_page - 1) * self.resource_per_page + 1
            if self.total > 0
            else 0,
            "to": self.current_page * self.resource_per_page
            if self.total > 0
            else 0,
        }
        data["meta"] = meta

        return data

    def to_json(self, **kwargs) -> str:
        """Convert the resource collection to JSON string."""
        import json
        data = self.to_array()
        return json.dumps(data, **kwargs)

    @classmethod
    def make(
        cls,
        resources: List[Any],
        per_page: int = 15,
        page: int = 1,
        **kwargs: Any,
    ) -> "ResourceCollection":
        """Create a ResourceCollection from a list of resources."""
        collection = cls()
        collection.resource_per_page = per_page
        collection.current_page = page
        # Set resources
        for resource in resources:
            collection.resources.append(JsonResource().set_resource(resource))
        collection.total = len(resources)
        # Calculate last page
        if per_page > 0:
            collection.last_page = (len(resources) + per_page - 1) // per_page
        return collection