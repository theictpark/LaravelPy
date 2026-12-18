"""API resource for PostResource."""

from laravelpy_api_resources import JsonResource


class PostResource(JsonResource):
    """PostResource resource."""

    def to_array(self, request) -> dict:
        return {
            "id": self.id,
            # "name": self.name,
        }
