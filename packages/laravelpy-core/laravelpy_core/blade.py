"""LaravelPy Blade Template Engine - Blade to Jinja2 compiler."""

from __future__ import annotations

import re
import os
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
from functools import lru_cache

# Blade directive patterns
BLADE_PATTERNS = [
    # @extends('layout')
    (r'@extends\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% extends "\1" %}'),

    # @vite() - Laravel Vite helper
    (r'@vite\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'<script type="module" src="{{ asset("\1") }}"></script>'),

    # @section('name')
    (r'@section\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% block \1 %}'),

    # @section('name', 'content')
    (r'@section\s*\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]*)[\'"]\s*\)', r'{% block \1 %}\2{% endblock %}'),

    # @endsection / @stop
    (r'@(endsection|stop)\b', r'{% endblock %}'),

    # @show (show section and stop)
    (r'@show\b', r'{% endblock %}'),

    # @yield('name')
    (r'@yield\s*\(\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*[\'"]([^\'"]*)[\'"])?\s*\)', r'{% block \1 %}\2{% endblock %}'),

    # @include('view', ['data' => $value])
    (r'@include\s*\(\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*(\[.*?\]))?\s*\)', r'{% include "\1" with \2 %}'),

    # @includeIf('view', ['data' => $value])
    (r'@includeIf\s*\(\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*(\[.*?\]))?\s*\)', r'{% if \1 is defined %}{% include "\1" with \2 %}{% endif %}'),

    # @includeWhen($condition, 'view', ['data' => $value])
    (r'@includeWhen\s*\(\s*([^,]+)\s*,\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*(\[.*?\]))?\s*\)', r'{% if \1 %}{% include "\2" with \3 %}{% endif %}'),

    # @includeUnless($condition, 'view', ['data' => $value])
    (r'@includeUnless\s*\(\s*([^,]+)\s*,\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*(\[.*?\]))?\s*\)', r'{% if not \1 %}{% include "\2" with \3 %}{% endif %}'),

    # @each('view', $items, 'item')
    (r'@each\s*\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*\$(\w+)\s*,\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*[\'"]([^\'"]*)[\'"])?\s*\)',
     r'{% for \3 in \2 %}{% include "\1" with {\3: \3} %}{% if \4 %}{% include "\4" %}{% endif %}{% endfor %}'),

    # @component('component', ['data' => $value])
    (r'@component\s*\(\s*[\'"]([^\'"]+)[\'"]\s*(?:,\s*(\[.*?\]))?\s*\)', r'{% include "\1" with \2 %}'),

    # @endcomponent
    (r'@endcomponent\b', r''),

    # @slot('name')
    (r'@slot\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% block \1 %}'),

    # @endslot
    (r'@endslot\b', r'{% endblock %}'),

    # @if / @endif
    (r'@if\s*\(\s*(.+?)\s*\)', r'{% if \1 %}'),
    (r'@endif\b', r'{% endif %}'),

    # @elseif / @else
    (r'@elseif\s*\(\s*(.+?)\s*\)', r'{% elif \1 %}'),
    (r'@else\b', r'{% else %}'),

    # @unless / @endunless
    (r'@unless\s*\(\s*(.+?)\s*\)', r'{% if not \1 %}'),
    (r'@endunless\b', r'{% endif %}'),

    # @for / @endfor
    (r'@for\s*\(\s*(.+?)\s*\)', r'{% for \1 %}'),
    (r'@endfor\b', r'{% endfor %}'),

    # @foreach / @endforeach
    (r'@foreach\s*\(\s*(.+?)\s*\)', r'{% for \1 %}'),
    (r'@endforeach\b', r'{% endfor %}'),

    # @forelse / @empty / @endforelse
    (r'@forelse\s*\(\s*(.+?)\s*\)', r'{% for \1 %}'),
    (r'@empty\b', r'{% else %}'),
    (r'@endforelse\b', r'{% endfor %}'),

    # @while / @endwhile
    (r'@while\s*\(\s*(.+?)\s*\)', r'{% while \1 %}'),
    (r'@endwhile\b', r'{% endwhile %}'),

    # @break / @continue
    (r'@break\s*\(\s*([^)]*)\s*\)', r'{% if \1 %}{% break %}{% endif %}'),
    (r'@continue\s*\(\s*([^)]*)\s*\)', r'{% if \1 %}{% continue %}{% endif %}'),
    (r'@break\b', r'{% break %}'),
    (r'@continue\b', r'{% continue %}'),

    # @isset / @endisset
    (r'@isset\s*\(\s*(.+?)\s*\)', r'{% if \1 is defined %}'),
    (r'@endisset\b', r'{% endif %}'),

    # @empty / @endempty
    (r'@empty\s*\(\s*(.+?)\s*\)', r'{% if \1 is not defined or \1 is empty %}'),
    (r'@endempty\b', r'{% endif %}'),

    # @auth / @endauth
    (r'@auth\s*\(\s*([^)]*)\s*\)', r'{% if auth.check(\1) %}'),
    (r'@endauth\b', r'{% endif %}'),

    # @guest / @endguest
    (r'@guest\s*\(\s*([^)]*)\s*\)', r'{% if not auth.check(\1) %}'),
    (r'@endguest\b', r'{% endif %}'),

    # @production / @endproduction
    (r'@production\b', r'{% if app.env == "production" %}'),
    (r'@endproduction\b', r'{% endif %}'),

    # @env / @endenv
    (r'@env\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% if app.env == "\1" %}'),
    (r'@endenv\b', r'{% endif %}'),

    # @hasSection / @sectionMissing
    (r'@hasSection\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% if \1 is defined %}'),
    (r'@sectionMissing\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% if \1 is not defined %}'),

    # @php / @endphp
    (r'@php\b', r'{% set %}'),
    (r'@endphp\b', r'{% endset %}'),

    # @once
    (r'@once\b', r'{% if not _blade_once_seen %}{% set _blade_once_seen = true %}'),

    # @stack / @push / @prepend
    (r'@stack\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% block \1 %}{% endblock %}'),
    (r'@push\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% block \1 %}{% endblock %}{% set \1 = \1 ~ '),
    (r'@prepend\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% block \1 %}{% endblock %}{% set \1 = '),
    (r'@endpush\b', r'{% endblock %}'),
    (r'@endprepend\b', r'{% endblock %}'),

    # @inject
    (r'@inject\s*\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]+)[\'"]\s*\)', r'{% set \1 = app.make("\2") %}'),

    # @can / @cannot / @endcan
    (r'@can\s*\(\s*(.+?)\s*\)', r'{% if auth.can(\1) %}'),
    (r'@cannot\s*\(\s*(.+?)\s*\)', r'{% if not auth.can(\1) %}'),
    (r'@endcan\b', r'{% endif %}'),

    # @verbatim / @endverbatim
    (r'@verbatim\b', r'{% verbatim %}'),
    (r'@endverbatim\b', r'{% endverbatim %}'),

    # {{ $variable }} -> {{ variable }}
    (r'\{\{\s*\$(\w+(?:\.\w+)*)\s*\}\}', r'{{\1}}'),

    # {!! $variable !!} -> {{ variable | safe }}
    (r'\{\{!!\s*\$(\w+(?:\.\w+)*)\s*!!\}\}', r'{{\1 | safe}}'),

    # @if, @elseif, @while, @unless conditions - strip $ from variables
    (r'@(if|elseif|while|unless)\s*\(\s*\$(\w+(?:\.\w+)*)\s*\)', r'@\1(\2)'),

    # @for, @foreach conditions with $variables
    (r'@(for|foreach)\s*\(\s*\$(\w+(?:\.\w+)*)\s+as\s+\$(\w+)', r'@\1(\2 as \3)'),

    # {{-- comment --}} -> {# comment #}
    (r'\{\{--\s*(.*?)\s*--\}\}', r'{# \1 #}'),
]


class BladeCompiler:
    """Compiles Blade templates to Jinja2 templates."""

    def __init__(self):
        self.custom_directives: Dict[str, Callable] = {}
        self._cache: Dict[str, str] = {}

    def compile(self, source: str) -> str:
        """Compile Blade source to Jinja2 template."""
        # Check cache
        if source in self._cache:
            return self._cache[source]

        result = source

        # Pre-process: strip $ from variables in directives
        # This handles @if($var), @foreach($items as $item), etc.
        result = self._strip_dollar_variables(result)

        # Apply patterns
        for pattern, replacement in BLADE_PATTERNS:
            result = re.sub(pattern, replacement, result, flags=re.DOTALL | re.MULTILINE)

        # Handle custom directives
        for name, handler in self.custom_directives.items():
            pattern = rf'@{re.escape(name)}\b'
            result = re.sub(pattern, lambda m: handler(m), result)

        # Cache result
        self._cache[source] = result
        return result

    def _strip_dollar_variables(self, source: str) -> str:
        """Strip $ prefix from variables in Blade directives."""
        # @if, @elseif, @while, @unless - strip $ from variable conditions
        source = re.sub(
            r'@(if|elseif|while|unless)\s*\(\s*\$(\w+(?:\.\w+)*)\s*\)',
            r'@\1(\2)',
            source
        )
        # @foreach($items as $item) -> {% for item in items %}
        source = re.sub(
            r'@foreach\s*\(\s*\$(\w+(?:\.\w+)*)\s+as\s+\$(\w+)\s*\)',
            r'{% for \2 in \1 %}',
            source
        )
        # @for($i = 0; $i < $count; $i++) -> {% for i in range(count) %}
        source = re.sub(
            r'@for\s*\(\s*\$(\w+)\s*=\s*(\d+)\s*;\s*\$(\w+)\s*[<>=!]+\s*\$(\w+)\s*;\s*\$(\w+)\s*\+\+\s*\)',
            r'{% for \1 in range(\2, \4) %}',
            source
        )
        # @for($i = 0; $i < count($items); $i++)
        source = re.sub(
            r'@for\s*\(\s*\$(\w+)\s*=\s*(\d+)\s*;\s*\$(\w+)\s*<\s*count\(\$(\w+)\)\s*;\s*\$(\w+)\s*\+\+\s*\)',
            r'{% for \1 in range(\2, \4|length) %}',
            source
        )
        return source

    def compile_file(self, input_path: str, output_path: str = None) -> str:
        """Compile a Blade file to Jinja2."""
        with open(input_path, 'r', encoding='utf-8') as f:
            source = f.read()

        compiled = self.compile(source)

        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(compiled)

        return compiled

    def directive(self, name: str, handler: Callable) -> None:
        """Register a custom Blade directive."""
        self.custom_directives[name] = handler

    def clear_cache(self) -> None:
        """Clear compilation cache."""
        self._cache.clear()


class BladeTemplate:
    """Blade template that compiles on-the-fly."""

    def __init__(self, source: str, compiler: BladeCompiler = None):
        self.source = source
        self.compiler = compiler or BladeCompiler()
        self._compiled: Optional[str] = None

    @property
    def compiled(self) -> str:
        if self._compiled is None:
            self._compiled = self.compiler.compile(self.source)
        return self._compiled

    def render(self, context: Dict[str, Any] = None) -> str:
        """Render the template with context."""
        from jinja2 import Environment, DictLoader
        env = Environment(loader=DictLoader({'template': self.compiled}))
        template = env.get_template('template')
        return template.render(**(context or {}))


class BladeViewFactory:
    """View factory that supports Blade templates."""

    def __init__(self, views_path: str = 'resources/views', cache_path: str = None):
        self.views_path = Path(views_path)
        self.cache_path = Path(cache_path) if cache_path else self.views_path / '.blade_cache'
        self.compiler = BladeCompiler()
        self._env = None
        self._compiled_cache: Dict[str, str] = {}

    @property
    def environment(self):
        if self._env is None:
            from jinja2 import Environment, FileSystemLoader
            self._env = Environment(
                loader=FileSystemLoader(str(self.views_path)),
                autoescape=True,
            )
        return self._env

    def exists(self, name: str) -> bool:
        """Check if a Blade view exists."""
        for ext in ['.blade.html', '.blade.php', '.blade.jinja', '.blade']:
            path = self.views_path / f"{name.replace('.', '/')}{ext}"
            if path.exists():
                return True
        return False

    def _get_compiled(self, name: str) -> str:
        """Get compiled template, caching result."""
        if name not in self._compiled_cache:
            blade_path = None
            for ext in ['.blade.html', '.blade.php', '.blade.jinja', '.blade']:
                path = self.views_path / f"{name.replace('.', '/')}{ext}"
                if path.exists():
                    blade_path = path
                    break

            if not blade_path:
                raise FileNotFoundError(f"Blade view not found: {name}")

            with open(blade_path, 'r', encoding='utf-8') as f:
                source = f.read()

            self._compiled_cache[name] = self.compiler.compile(source)

        return self._compiled_cache[name]

    def _get_all_compiled(self, name: str, compiled_set: set = None) -> Dict[str, str]:
        """Get all compiled templates including layouts recursively."""
        if compiled_set is None:
            compiled_set = set()

        if name in compiled_set:
            return {}

        compiled_set.add(name)
        result = {name: self._get_compiled(name)}

        # Check for extends in this template
        compiled = result[name]
        import re
        extends_match = re.search(r'{%\s*extends\s+[\'"]([^\'"]+)[\'"]\s*%}', compiled)
        if extends_match:
            layout_name = extends_match.group(1)
            layout_compiled = self._get_all_compiled(layout_name, compiled_set)
            result.update(layout_compiled)

        return result

    def render(self, name: str, data: Dict[str, Any] = None) -> str:
        """Render a Blade view."""
        # Get all compiled templates including layouts
        all_compiled = self._get_all_compiled(name)

        from jinja2 import Environment, DictLoader
        env = Environment(loader=DictLoader(all_compiled), autoescape=True)

        # Add Laravel-like helpers to globals
        def asset(path: str, secure: bool = None) -> str:
            base = "http://localhost"
            return f"{base}/{path.lstrip('/')}"

        def route(name: str, parameters: Dict = None, absolute: bool = True) -> str:
            params = parameters or {}
            param_str = ''.join(f'/{v}' for v in params.values())
            base = "http://localhost"
            return f"{base}/{name}{param_str}"

        def url(path: str = "", parameters: Dict = None, secure: bool = None) -> str:
            params = parameters or {}
            param_str = ''.join(f'/{v}' for v in params.values())
            base = "http://localhost"
            return f"{base}/{path.lstrip('/')}{param_str}"

        def csrf_token() -> str:
            return ""

        def csrf_field() -> str:
            return '<input type="hidden" name="_token" value="">'

        def method_field(method: str) -> str:
            return f'<input type="hidden" name="_method" value="{method.upper()}">'

        def old(key: str, default: Any = "") -> Any:
            return default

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

        env.globals.update({
            'asset': asset,
            'route': route,
            'url': url,
            'csrf_token': csrf_token,
            'csrf_field': csrf_field,
            'method_field': method_field,
            'old': old,
            'class_names': class_names,
        })

        template = env.get_template(name)
        return template.render(**(data or {}))

    def compile_to_cache(self, name: str) -> str:
        """Compile Blade view to cache file."""
        blade_path = None
        for ext in ['.blade.html', '.blade.php', '.blade.jinja', '.blade']:
            path = self.views_path / f"{name.replace('.', '/')}{ext}"
            if path.exists():
                blade_path = path
                break

        if not blade_path:
            raise FileNotFoundError(f"Blade view not found: {name}")

        with open(blade_path, 'r', encoding='utf-8') as f:
            source = f.read()

        compiled = self.compiler.compile(source)

        # Write to cache
        cache_file = self.cache_path / f"{name.replace('.', '_')}.jinja"
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_file, 'w', encoding='utf-8') as f:
            f.write(compiled)

        return compiled


# Global Blade compiler instance
_blade_compiler = BladeCompiler()
_blade_view_factory: Optional[BladeViewFactory] = None


def get_blade_compiler() -> BladeCompiler:
    """Get global Blade compiler."""
    return _blade_compiler


def get_blade_view_factory() -> BladeViewFactory:
    """Get global Blade view factory."""
    global _blade_view_factory
    if _blade_view_factory is None:
        _blade_view_factory = BladeViewFactory()
    return _blade_view_factory


def blade(template: str, data: Dict[str, Any] = None) -> str:
    """Render a Blade template."""
    return get_blade_view_factory().render(template, data)


def compile_blade_file(input_path: str, output_path: str = None) -> str:
    """Compile a Blade file to Jinja2."""
    return _blade_compiler.compile_file(input_path, output_path)


# Register common custom directives
def _register_default_directives():
    """Register default custom directives."""

    # @datetime($date, $format)
    _blade_compiler.directive('datetime', lambda m: f'{{{{ \1 | date("\2") }}}}')

    # @money($amount, $currency)
    _blade_compiler.directive('money', lambda m: f'{{{{ \1 | money("\2") }}}}')

    # @nl2br
    _blade_compiler.directive('nl2br', lambda m: '{{ \1 | nl2br }}')

_register_default_directives()


__all__ = [
    'BladeCompiler',
    'BladeTemplate',
    'BladeViewFactory',
    'get_blade_compiler',
    'get_blade_view_factory',
    'blade',
    'compile_blade_file',
    'BLADE_PATTERNS',
]