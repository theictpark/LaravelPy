"""JsonApiResource for JSON:API document format."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from laravelpy_api_resources.json_resource import JsonResource


@dataclass
class JsonApiResource(JsonResource):
    """Resource for JSON:API document format.

    Implements the JSON:API specification at https://jsonapi.org/
    """

    resource: Any | None = None
    _includes: Dict[str, "JsonResource"] = field(default_factory=dict, repr=False)
    _excludes: List[str] = field(default_factory=list, repr=False)
    _meta: Dict[str, Any] = field(default_factory=dict, repr=False)
    _links: Dict[str, str] = field(default_factory=dict, repr=False)
    _relationships: Dict[str, "JsonApiRelationships"] = field(
        default_factory=dict, repr=False
    )

    def set_relationships(
        self,
        relationships: Dict[str, "JsonApiRelationships"],
    ) -> "JsonApiResource":
        """Set the relationships for the resource."""
        self._relationships = relationships
        return self

    def add_relationship(
        self,
        name: str,
        related_resource: "JsonApiResource",
        meta: Optional[Dict[str, Any]] = None,
        links: Optional[Dict[str, str]] = None,
    ) -> "JsonApiResource":
        """Add a relationship to another resource."""
        if name not in self._relationships:
            self._relationships[name] = JsonApiRelationships()
        self._relationships[name].set_resource(related_resource)
        if meta:
            self._relationships[name].meta = meta
        if links:
            self._relationships[name].links = links
        return self

    def to_document(self) -> Dict[str, Any]:
        """Convert to a full JSON:API document."""
        if self.resource is None:
            return {}

        data: Dict[str, Any] = {"type": self._get_type()}

        # Add id
        resource_id = self._get_id()
        if resource_id is not None:
            data["id"] = resource_id

        # Add attributes
        attributes = self._get_attributes()
        if attributes:
            data["attributes"] = attributes

        # Add relationships
        if self._relationships:
            relationships = {}
            for name, relationship in self._relationships.items():
                relationships[name] = relationship.to_json_api()
            data["relationships"] = relationships

        # Add links
        if self._links:
            data["links"] = self._links

        # Add meta
        if self._meta:
            data["meta"] = self._meta

        return data

    def to_json_api(self) -> Dict[str, Any]:
        """Convert resource to JSON:API format (for inclusion in collection)."""
        doc = self.to_document()
        return {"data": doc}

    def _get_type(self) -> str:
        """Get the resource type (default to class name lowercased)."""
        if self.resource is not None:
            # Try to get the type from the resource
            if hasattr(self.resource, "__class__"):
                return self.resource.__class__.__name__.lower()
        return "resource"

    def _get_id(self) -> str | None:
        """Get the resource id."""
        if self.resource is not None:
            if hasattr(self.resource, "id"):
                return str(self.resource.id)
            if hasattr(self.resource, "__dict__"):
                d = self.resource.__dict__
                for key in ("id", "uuid", "primary_key"):
                    if key in d:
                        return str(d[key])
        return None

    def _get_attributes(self) -> Dict[str, Any]:
        """Get the resource attributes."""
        if self.resource is None:
            return {}

        if hasattr(self.resource, "__dict__"):
            d = self.resource.__dict__
        else:
            d = {}

        # Filter out internal/private attributes
        attributes: Dict[str, Any] = {}
        for key, value in d.items():
            if key.startswith("_"):
                continue
            # Skip relationships
            if key in ("relationships", "relationship", "links", "type", "id", "meta"):
                continue
            attributes[key] = value

        return attributes


@dataclass
class JsonApiRelationships:
    """Container for resource relationships."""

    resource: Any | None = None
    _includes: Dict[str, JsonResource] = field(default_factory=dict, repr=False)
    _meta: Dict[str, Any] = field(default_factory=dict, repr=False)
    _links: Dict[str, str] = field(default_factory=dict, repr=False)

    def set_resource(self, resource: Any) -> "JsonApiRelationships":
        """Set the related resource."""
        self.resource = resource
        return self

    def to_json_api(self) -> Dict[str, Any]:
        """Convert relationship to JSON:API format."""
        if self.resource is None:
            return {"data": None}

        # Check if this is a collection relationship
        from laravelpy_api_resources.resource_collection import ResourceCollection

        if isinstance(self.resource, ResourceCollection):
            # Collection relationship
            data = []
            for item in self.resource.resources:
                if hasattr(item, "to_document"):
                    data.append(item.to_document())
                else:
                    data.append({"type": item.__class__.__name__.lower()})
            return {"data": data}

        # Single resource relationship
        if hasattr(self.resource, "to_document"):
            return {"data": self.resource.to_document()}
        return {"data": {"type": self.resource.__class__.__name__.lower()}}

    def add_include(self, *resources: JsonResource) -> "JsonApiRelationships":
        """Add included resources."""
        for resource in resources:
            key = resource.__class__.__name__.lower()
            self._includes[key] = resource
        return self

    def add_meta(self, key: str, value: Any) -> "JsonApiRelationships":
        """Add meta to relationships."""
        self._meta[key] = value
        return self

    def add_link(self, key: str, value: str) -> "JsonApiRelationships":
        """Add link to relationships."""
        self._links[key] = value
        return self