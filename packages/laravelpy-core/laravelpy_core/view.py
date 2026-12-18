"""LaravelPy View and Template Engine (Jinja2)."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union
import os
import sys
import importlib.util

# Load core modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _this_dir)

spec = importlib.util.spec_from_file_location('laravelpy_responses', os.path.join(_this_dir, 'responses.py'))
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
Response = res_mod.Response
JsonResponse = res_mod.JsonResponse

spec = importlib.util.spec_from_file_location('laravelpy_application', os.path.join(_this_dir, 'application.py'))
app_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_mod)
Application = app_mod.Application

spec = importlib.util.spec_from_file_location('laravelpy_container', os.path.join(_this_dir, 'container.py'))
container_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(container_mod)
Container = container_mod.Container


class ViewResponse(Response):
    """
    LaravelPy View Response.

    Renders a Jinja2 template and returns the HTML response.
    """

    def __init__(
        self,
        template: str,
        data: Optional[Dict[str, Any]] = None,
        status: int = 200,
        headers: Optional[Dict[str, str]] = None,
        view_factory: Optional["ViewFactory"] = None,
    ) -> None:
        self.template = template
        self.data = data or {}
        self.view_factory = view_factory
        self._rendered_content: Optional[str] = None

        super().__init__(content="", status=status, headers=headers, mimetype="text/html")

    def render(self) -> str:
        """Render the template to string."""
        if self._rendered_content is not None:
            return self._rendered_content

        if self.view_factory is None:
            # Lazy import to avoid circular dependency
            from .view import get_view_factory
            self.view_factory = get_view_factory()

        self._rendered_content = self.view_factory.render(self.template, self.data)
        self.content = self._rendered_content
        return self._rendered_content

    def __str__(self) -> str:
        if self._rendered_content is None:
            self.render()
        return super().__str__()

    def __bytes__(self) -> bytes:
        if self._rendered_content is None:
            self.render()
        return super().__bytes__()


class ViewFactory:
    """
    LaravelPy View Factory.

    Manages Jinja2 environment and template rendering.
    Provides Laravel-like view helpers and composers.
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self._environment = None
        self._paths: List[str] = []
        self._composers: Dict[str, List[Callable]] = {}
        self._shared_data: Dict[str, Any] = {}
        self._extensions: List[str] = []

        # Get view paths from config
        self._paths = app.config_get("view.paths", ["resources/views"])
        self._extensions = app.config_get("view.extensions", [".html", ".jinja", ".jinja2"])

    @property
    def environment(self):
        """Get or create Jinja2 environment."""
        if self._environment is None:
            self._environment = self._create_environment()
        return self._environment

    def _create_environment(self):
        """Create Jinja2 environment with Laravel-like configuration."""
        from jinja2 import Environment, FileSystemLoader, select_autoescape

        # Filter out non-existent paths
        existing_paths = [p for p in self._paths if os.path.exists(p)]
        if not existing_paths:
            existing_paths = ["."]

        loader = FileSystemLoader(existing_paths)
        env = Environment(
            loader=loader,
            autoescape=select_autoescape(['html', 'xml', 'jinja', 'jinja2']),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

        # Add Laravel-like globals and filters
        self._add_laravel_globals(env)
        self._add_laravel_filters(env)
        self._add_laravel_functions(env)

        return env

    def _add_laravel_globals(self, env) -> None:
        """Add Laravel-like global variables."""
        env.globals.update({
            'app': self.app,
            'config': self.app.config,
            'request': None,  # Set per request
            'session': None,  # Set per request
            'auth': None,  # Set per request
            'errors': None,  # Set per request
        })

    def _add_laravel_filters(self, env) -> None:
        """Add Laravel-like filters."""
        # str_limit
        def str_limit(value: str, limit: int = 100, end: str = "...") -> str:
            if len(value) <= limit:
                return value
            return value[:limit].rsplit(' ', 1)[0] + end

        env.filters['str_limit'] = str_limit
        env.filters['limit'] = str_limit

        # ucfirst
        def ucfirst(value: str) -> str:
            return value[:1].upper() + value[1:] if value else value

        env.filters['ucfirst'] = ucfirst

        # studly_case
        def studly_case(value: str) -> str:
            return ''.join(word.capitalize() for word in value.replace('_', ' ').replace('-', ' ').split())

        env.filters['studly_case'] = studly_case
        env.filters['studly'] = studly_case

        # snake_case
        def snake_case(value: str) -> str:
            import re
            s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', value)
            return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

        env.filters['snake_case'] = snake_case
        env.filters['snake'] = snake_case

        # kebab_case
        def kebab_case(value: str) -> str:
            return snake_case(value).replace('_', '-')

        env.filters['kebab_case'] = kebab_case
        env.filters['kebab'] = kebab_case

        # class_names (conditional classes)
        def class_names(*classes: Any) -> str:
            result = []
            for c in classes:
                if isinstance(c, dict):
                    result.extend([k for k, v in c.items() if v])
                elif isinstance(c, (list, tuple)):
                    result.extend([x for x in c if x])
                elif c:
                    result.append(str(c))
            return ' '.join(result)

        env.filters['class_names'] = class_names
        env.globals['class_names'] = class_names

    def _add_laravel_functions(self, env) -> None:
        """Add Laravel-like helper functions."""
        # route() helper
        def route(name: str, parameters: Optional[Dict[str, Any]] = None, absolute: bool = True) -> str:
            # In full implementation, this would use the router
            params = parameters or {}
            param_str = ''.join(f'/{v}' for v in params.values())
            base = self.app.config_get("app.url", "http://localhost")
            return f"{base}/{name}{param_str}"

        env.globals['route'] = route

        # asset() helper
        def asset(path: str, secure: Optional[bool] = None) -> str:
            base = self.app.config_get("app.asset_url", self.app.config_get("app.url", "http://localhost"))
            if secure is None:
                secure = base.startswith("https")
            return f"{base}/{path.lstrip('/')}"

        env.globals['asset'] = asset

        # url() helper
        def url(path: str = "", parameters: Optional[Dict[str, Any]] = None, secure: Optional[bool] = None) -> str:
            base = self.app.config_get("app.url", "http://localhost")
            params = parameters or {}
            param_str = ''.join(f'/{v}' for v in params.values())
            return f"{base}/{path.lstrip('/')}{param_str}"

        env.globals['url'] = url

        # csrf_field() helper
        def csrf_field() -> str:
            token = ""
            if hasattr(self.app, 'session') and self.app.session:
                token = self.app.session.get("_token", "")
            return f'<input type="hidden" name="_token" value="{token}">'

        env.globals['csrf_field'] = csrf_field

        # csrf_token() helper
        def csrf_token() -> str:
            if hasattr(self.app, 'session') and self.app.session:
                return self.app.session.get("_token", "")
            return ""

        env.globals['csrf_token'] = csrf_token

        # method_field() helper
        def method_field(method: str) -> str:
            return f'<input type="hidden" name="_method" value="{method.upper()}">'

        env.globals['method_field'] = method_field

        # old() helper
        def old(key: str, default: Any = "") -> Any:
            if hasattr(self.app, 'session') and self.app.session:
                return self.app.session.get_flashdata(f"old.{key}", default)
            return default

        env.globals['old'] = old

    def render(self, template: str, data: Optional[Dict[str, Any]] = None) -> str:
        """
        Render a template with data.

        :param template: Template name (e.g., "home", "users.index")
        :param data: Data to pass to template
        :return: Rendered HTML string
        """
        # Prepare data
        render_data = dict(self._shared_data)
        if data:
            render_data.update(data)

        # Load and render template
        template_obj = self.environment.get_template(self._normalize_template(template))
        return template_obj.render(**render_data)

    def render_async(self, template: str, data: Optional[Dict[str, Any]] = None) -> Any:
        """Render a template asynchronously."""
        render_data = dict(self._shared_data)
        if data:
            render_data.update(data)

        template_obj = self.environment.get_template(self._normalize_template(template))
        return template_obj.render_async(**render_data)

    def _normalize_template(self, template: str) -> str:
        """Normalize template name to file path."""
        # Convert dot notation to path: users.index -> users/index
        normalized = template.replace('.', '/')

        # Add extension if not present
        if not any(normalized.endswith(ext) for ext in self._extensions):
            normalized += self._extensions[0]

        return normalized

    def exists(self, template: str) -> bool:
        """Check if a template exists."""
        try:
            self.environment.get_template(self._normalize_template(template))
            return True
        except Exception:
            return False

    def share(self, key: str, value: Any) -> None:
        """Share data with all views."""
        self._shared_data[key] = value

    def share_many(self, data: Dict[str, Any]) -> None:
        """Share multiple data with all views."""
        self._shared_data.update(data)

    def composer(self, views: Union[str, List[str]], callback: Callable) -> None:
        """
        Register a view composer.

        :param views: View name(s) or "*" for all views
        :param callback: Function(view_data) that modifies the data
        """
        if isinstance(views, str):
            views = [views]

        for view in views:
            if view not in self._composers:
                self._composers[view] = []
            self._composers[view].append(callback)

    def run_composers(self, template: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Run composers for a template."""
        # Check wildcard composers
        if "*" in self._composers:
            for callback in self._composers["*"]:
                callback(data)

        # Check specific template composers
        normalized = self._normalize_template(template)
        if normalized in self._composers:
            for callback in self._composers[normalized]:
                callback(data)

        return data

    def add_path(self, path: str) -> None:
        """Add a view path."""
        if path not in self._paths:
            self._paths.append(path)
            # Reset environment to pick up new path
            self._environment = None

    def add_extension(self, extension: str) -> None:
        """Add a template extension."""
        if extension not in self._extensions:
            self._extensions.append(extension)

    def get_paths(self) -> List[str]:
        """Get registered view paths."""
        return self._paths


class ViewComponent:
    """
    LaravelPy View Component base class.

    Provides a class-based approach to reusable UI components.
    """

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        self.data = data or {}
        self._view_factory: Optional[ViewFactory] = None

    def set_view_factory(self, factory: ViewFactory) -> None:
        """Set the view factory for rendering."""
        self._view_factory = factory

    def render(self) -> str:
        """Render the component - override in subclasses."""
        if self._view_factory:
            return self._view_factory.render(self.get_template(), self.get_data())
        return ""

    def get_template(self) -> str:
        """Get the component template name - override in subclasses."""
        class_name = self.__class__.__name__
        # Convert PascalCase to kebab-case
        import re
        name = re.sub('([A-Z]+)', r'-\1', class_name).lower().strip('-')
        return f"components.{name}"

    def get_data(self) -> Dict[str, Any]:
        """Get data for the component."""
        return self.data

    def __str__(self) -> str:
        return self.render()


class AnonymousComponent(ViewComponent):
    """
    Anonymous component rendered from a closure.
    """

    def __init__(self, template: str, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(data)
        self._template = template

    def get_template(self) -> str:
        return self._template


# Global view factory instance
_view_factory: Optional[ViewFactory] = None


def get_view_factory() -> ViewFactory:
    """Get the global view factory instance."""
    global _view_factory
    if _view_factory is None:
        # Create a minimal app for standalone usage
        from .application import Application
        app = Application()
        _view_factory = ViewFactory(app)
    return _view_factory


def set_view_factory(factory: ViewFactory) -> None:
    """Set the global view factory instance."""
    global _view_factory
    _view_factory = factory


def view(template: str, data: Optional[Dict[str, Any]] = None, status: int = 200) -> ViewResponse:
    """Helper function to create a view response."""
    factory = get_view_factory()
    return ViewResponse(template, data, status, view_factory=factory)


def view_exists(template: str) -> bool:
    """Check if a view exists."""
    return get_view_factory().exists(template)


def share(key: str, value: Any) -> None:
    """Share data with all views."""
    get_view_factory().share(key, value)


def composer(views: Union[str, List[str]], callback: Callable) -> None:
    """Register a view composer."""
    get_view_factory().composer(views, callback)