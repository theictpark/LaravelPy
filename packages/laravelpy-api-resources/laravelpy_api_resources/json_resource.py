"""JsonResource base class for transforming single models/resources."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


class ResourceField:
    """A resource field that can be included or excluded."""

    def __init__(self, name: str, value: Any | Callable[[Any], Any] | None = None):
        self.name = name
        self.value = value

    def resolve(self, resource: "JsonResource") -> Any:
        """Resolve the field value from the resource."""
        if callable(self.value):
            return self.value(resource)
        if self.value is not None:
            return resource.get(self.value, self.value)
        return None


@dataclass
class JsonResource:
    """Base class for API Resource transformation.

    This is the foundation for transforming model data into API responses.
    Subclasses define which attributes to include and how to format them.
    """

    resource: Any | None = None
    _includes: Dict[str, "JsonResource"] = field(default_factory=dict, repr=False)
    _excludes: List[str] = field(default_factory=list, repr=False)
    _meta: Dict[str, Any] = field(default_factory=dict, repr=False)

    def set_resource(self, resource: Any) -> "JsonResource":
        """Set the resource/model to transform."""
        self.resource = resource
        return self

    def get_resource(self) -> Any | None:
        """Get the transformed resource."""
        return self.resource

    def include(self, *resources: "JsonResource") -> "JsonResource":
        """Include related resources."""
        for resource in resources:
            key = resource.__class__.__name__.lower()
            self._includes[key] = resource
        return self

    def exclude(self, *field_names: str) -> "JsonResource":
        """Exclude specified fields."""
        self._excludes.extend(field_names)
        return self

    def meta(self, key: str, value: Any) -> "JsonResource":
        """Add metadata to the resource."""
        self._meta[key] = value
        return self

    def to_array(self) -> Dict[str, Any]:
        """Convert the resource to an array representation."""
        if self.resource is None:
            return {}

        data: Dict[str, Any] = {}

        # Get all attributes/fields from the resource class
        # In a real implementation, this would inspect the subclass
        # For now, we'll use a simple approach
        if hasattr(self.resource, "__dict__"):
            resource_dict = self.resource.__dict__
        else:
            resource_dict = {}

        # Process fields - this would be overridden by subclass definitions
        # The subclass defines which fields to include via class attributes
        for key, value in resource_dict.items():
            # Skip private attributes and internal fields
            if key.startswith("_") or key in self._excludes:
                continue

            # Check if this field should be included
            if key in self._includes:
                # Handle include logic
                pass

            # Add the field value
            data[key] = value

        # Add includes
        for key, included_resource in self._includes.items():
            data[key] = included_resource.to_array()

        # Add meta
        if self._meta:
            data["meta"] = self._meta

        return data

    def to_json(self, **kwargs) -> str:
        """Convert the resource to JSON string."""
        import json
        data = self.to_array()
        return json.dumps(data, **kwargs)

    def __getitem__(self, key: str) -> Any:
        """Allow array-access to resource data."""
        data = self.to_array()
        return data.get(key)

    def __contains__(self, key: str) -> bool:
        """Check if key exists in resource data."""
        return key in self.to_array()

    def __iter__(self):
        """Iterate over resource data."""
        return iter(self.to_array())

    def __len__(self) -> int:
        """Get the number of fields."""
        return len(self.to_array())

    def __repr__(self) -> str:
        return f"JsonResource({self.to_array()})"


class JsonCollectionResource(JsonResource):
    """Resource for collections of items."""

    def __init__(self, *resources: JsonResource):
        super().__init__()
        self._resources = resources

    def to_array(self) -> Dict[str, Any]:
        """Convert collection resources to array."""
        if self.resource is None:
            return {"data": []}

        data = {"data": []}

        if hasattr(self.resource, "__iter__"):
            items = list(self.resource)
        else:
            items = [self.resource]

        for item in items:
            resource = JsonResource().set_resource(item)
            data["data"].append(resource.to_array())

        # Add meta
        if self._meta:
            data["meta"] = self._meta

        return data

    def to_json(self, **kwargs) -> str:
        """Convert the collection resource to JSON string."""
        import json
        data = self.to_array()
        return json.dumps(data, **kwargs)