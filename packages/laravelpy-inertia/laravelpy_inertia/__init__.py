"""laravelpy-inertia: Inertia.js integration with shared props, partial reloads, and more."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable, Union
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class InertiaResponse:
    """Inertia response for rendering views."""

    component: str
    props: Dict[str, Any]
    url: str
    version: Optional[str] = None
    clear_history: bool = False
    encrypt_history: bool = False

    def to_json(self) -> str:
        """Serialize to JSON for Inertia response."""
        return json.dumps({
            "component": self.component,
            "props": self.props,
            "url": self.url,
            "version": self.version,
            "clearHistory": self.clear_history,
            "encryptHistory": self.encrypt_history,
        })


@dataclass
class InertiaMiddleware:
    """Middleware for handling Inertia requests."""

    version: Optional[str] = None
    asset_version: Optional[str] = None

    def is_inertia_request(self, request: Any) -> bool:
        """Check if request is an Inertia request."""
        return request.headers.get("X-Inertia") == "true"

    def process_request(self, request: Any) -> Optional[Any]:
        """Process incoming Inertia request."""
        if not self.is_inertia_request(request):
            return None

        # Handle partial reloads
        if partial_data := request.headers.get("X-Inertia-Partial-Data"):
            request.inertia_partial_data = partial_data.split(",")

        if partial_component := request.headers.get("X-Inertia-Partial-Component"):
            request.inertia_partial_component = partial_component

        return None

    def process_response(self, request: Any, response: Any) -> Any:
        """Process response for Inertia requests."""
        if not self.is_inertia_request(request):
            return response

        # Set Inertia headers
        response.headers["X-Inertia"] = "true"
        if self.version:
            response.headers["X-Inertia-Version"] = self.version

        return response


@dataclass
class SharedPropsManager:
    """Manages shared props across Inertia responses."""

    _shared: Dict[str, Any] = field(default_factory=dict)
    _lazy_shared: Dict[str, Callable] = field(default_factory=dict)

    def share(self, key: str, value: Any) -> "SharedPropsManager":
        """Share a prop globally."""
        self._shared[key] = value
        return self

    def share_many(self, props: Dict[str, Any]) -> "SharedPropsManager":
        """Share multiple props."""
        self._shared.update(props)
        return self

    def lazy(self, key: str, resolver: Callable) -> "SharedPropsManager":
        """Share a lazily evaluated prop."""
        self._lazy_shared[key] = resolver
        return self

    def get_shared(self) -> Dict[str, Any]:
        """Get all shared props, resolving lazy ones."""
        shared = dict(self._shared)
        for key, resolver in self._lazy_shared.items():
            try:
                shared[key] = resolver()
            except Exception as e:
                logger.warning(f"Failed to resolve lazy shared prop '{key}': {e}")
                shared[key] = None
        return shared

    def forget(self, *keys: str) -> "SharedPropsManager":
        """Remove shared props."""
        for key in keys:
            self._shared.pop(key, None)
            self._lazy_shared.pop(key, None)
        return self

    def has_shared(self, key: str) -> bool:
        """Check if a prop is shared."""
        return key in self._shared or key in self._lazy_shared


@dataclass
class Inertia:
    """Main Inertia class for rendering responses."""

    request: Any
    shared_props: SharedPropsManager
    version: Optional[str] = None
    asset_version: Optional[str] = None

    def render(
        self,
        component: str,
        props: Optional[Dict[str, Any]] = None,
        status: int = 200,
        headers: Optional[Dict[str, str]] = None,
    ) -> InertiaResponse:
        """Render an Inertia response."""
        merged_props = self.shared_props.get_shared()
        if props:
            merged_props.update(props)

        return InertiaResponse(
            component=component,
            props=merged_props,
            url=self.request.url if hasattr(self.request, "url") else "/",
            version=self.version,
        )

    def location(self, url: str) -> InertiaResponse:
        """Return a redirect response for Inertia."""
        return InertiaResponse(
            component="",
            props={},
            url=url,
            version=self.version,
        )

    def back(self, default: str = "/") -> InertiaResponse:
        """Redirect back to previous page."""
        referrer = self.request.headers.get("Referer", default)
        return self.location(referrer)

    def refresh(self) -> InertiaResponse:
        """Refresh current page."""
        return self.location(self.request.url)

    def partial(
        self,
        component: str,
        props: Dict[str, Any],
    ) -> InertiaResponse:
        """Render a partial reload response."""
        partial_props = self.shared_props.get_shared()
        partial_props.update(props)

        return InertiaResponse(
            component=component,
            props=partial_props,
            url=self.request.url,
            version=self.version,
        )

    def with_props(self, props: Dict[str, Any]) -> "Inertia":
        """Merge props into shared props for this request."""
        self.shared_props.share_many(props)
        return self


@dataclass
class InertiaRequest:
    """Extended request class for Inertia."""

    headers: Dict[str, str] = field(default_factory=dict)
    url: str = "/"
    method: str = "GET"
    inertia_partial_data: List[str] = field(default_factory=list)
    inertia_partial_component: Optional[str] = None

    def is_inertia(self) -> bool:
        """Check if this is an Inertia request."""
        return self.headers.get("X-Inertia") == "true"

    def is_partial(self) -> bool:
        """Check if this is a partial reload request."""
        return bool(self.inertia_partial_data or self.inertia_partial_component)

    def partial_data(self) -> List[str]:
        """Get partial data fields."""
        return self.inertia_partial_data

    def partial_component(self) -> Optional[str]:
        """Get partial component."""
        return self.inertia_partial_component


@dataclass
class FlashManager:
    """Manages flash data for Inertia."""

    _flash: Dict[str, Any] = field(default_factory=dict)

    def flash(self, key: str, value: Any) -> "FlashManager":
        """Flash a message for next request."""
        self._flash[key] = value
        return self

    def get(self, key: str, default: Any = None) -> Any:
        """Get flashed message and remove it."""
        return self._flash.pop(key, default)

    def all(self) -> Dict[str, Any]:
        """Get all flashed messages and clear."""
        flash = dict(self._flash)
        self._flash.clear()
        return flash

    def only(self, *keys: str) -> Dict[str, Any]:
        """Get only specified flashed messages."""
        result = {}
        for key in keys:
            if key in self._flash:
                result[key] = self._flash.pop(key)
        return result

    def except_keys(self, *keys: str) -> Dict[str, Any]:
        """Get all except specified keys."""
        return {
            k: v for k, v in self._flash.items()
            if k not in keys
        }


@dataclass
class AssetVersion:
    """Manages asset versioning for cache busting."""

    version: str = ""
    _resolver: Optional[Callable] = None

    def __call__(self) -> str:
        """Get current asset version."""
        if self._resolver:
            try:
                return self._resolver()
            except Exception:
                pass
        return self.version

    def resolve_with(self, resolver: Callable) -> "AssetVersion":
        """Set a custom version resolver."""
        self._resolver = resolver
        return self

    def set_version(self, version: str) -> "AssetVersion":
        """Set static version."""
        self.version = version
        return self


@dataclass
class InertiaServiceProvider:
    """Service provider for Inertia integration."""

    app: Any = None
    shared_props: SharedPropsManager = field(default_factory=SharedPropsManager)
    asset_version: AssetVersion = field(default_factory=AssetVersion)

    def boot(self) -> None:
        """Boot the Inertia service."""
        # Register middleware
        if self.app:
            self.app.middleware.append(InertiaMiddleware(
                version=self.asset_version(),
                asset_version=self.asset_version(),
            ))

    def register_shared(self, callback: Callable) -> "InertiaServiceProvider":
        """Register shared props from a callback."""
        shared = callback()
        self.shared_props.share_many(shared)
        return self

    def create_response(
        self,
        request: Any,
        component: str,
        props: Optional[Dict[str, Any]] = None,
    ) -> InertiaResponse:
        """Create an Inertia response."""
        inertia = Inertia(
            request=request,
            shared_props=self.shared_props,
            version=self.asset_version(),
            asset_version=self.asset_version(),
        )
        return inertia.render(component, props)


def create_inertia_service(
    app: Any = None,
    version: Optional[str] = None,
) -> InertiaServiceProvider:
    """Factory function to create Inertia service provider."""
    asset_version = AssetVersion()
    if version:
        asset_version.set_version(version)

    return InertiaServiceProvider(
        app=app,
        shared_props=SharedPropsManager(),
        asset_version=asset_version,
    )


# View response helpers
def inertia_render(
    request: Any,
    component: str,
    props: Optional[Dict[str, Any]] = None,
    shared_props: Optional[SharedPropsManager] = None,
    version: Optional[str] = None,
) -> InertiaResponse:
    """Helper to render Inertia response."""
    if shared_props is None:
        shared_props = SharedPropsManager()

    inertia = Inertia(
        request=request,
        shared_props=shared_props,
        version=version,
    )
    return inertia.render(component, props)


def inertia_redirect(url: str) -> InertiaResponse:
    """Create an Inertia redirect response."""
    return InertiaResponse(
        component="",
        props={},
        url=url,
    )


__all__ = [
    "InertiaResponse",
    "InertiaMiddleware",
    "SharedPropsManager",
    "Inertia",
    "InertiaRequest",
    "FlashManager",
    "AssetVersion",
    "InertiaServiceProvider",
    "create_inertia_service",
    "inertia_render",
    "inertia_redirect",
]