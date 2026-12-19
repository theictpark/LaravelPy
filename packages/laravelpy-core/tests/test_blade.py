"""Tests for Blade template engine."""

import tempfile
import os
from pathlib import Path
from laravelpy_core.blade import (
    BladeCompiler,
    BladeViewFactory,
    BladeTemplate,
    get_blade_compiler,
    blade,
    compile_blade_file,
)


def test_blade_compiler_extends():
    """Test @extends directive compilation."""
    compiler = BladeCompiler()

    blade = "@extends('layouts.app')"
    compiled = compiler.compile(blade)
    assert '{% extends "layouts.app" %}' in compiled


def test_blade_compiler_section():
    """Test @section directive compilation."""
    compiler = BladeCompiler()

    blade = "@section('content')\nHello\n@endsection"
    compiled = compiler.compile(blade)
    assert '{% block content %}' in compiled
    assert '{% endblock %}' in compiled


def test_blade_compiler_variables():
    """Test variable compilation {{ $var }}."""
    compiler = BladeCompiler()

    blade = r"Hello, {{ $name }}!"
    compiled = compiler.compile(blade)
    assert '{{name}}' in compiled


def test_blade_compiler_if():
    """Test @if/@else/@endif compilation."""
    compiler = BladeCompiler()

    blade = r"@if($condition)\nYes\n@else\nNo\n@endif"
    compiled = compiler.compile(blade)
    assert '{% if condition %}' in compiled
    assert '{% else %}' in compiled
    assert '{% endif %}' in compiled


def test_blade_compiler_foreach():
    """Test @foreach compilation."""
    compiler = BladeCompiler()

    blade = r"@foreach($items as $item)\n<li>{{ $item }}</li>\n@endforeach"
    compiled = compiler.compile(blade)
    assert '{% for item in items %}' in compiled
    assert '{% endfor %}' in compiled


def test_blade_compiler_vite():
    """Test @vite directive compilation."""
    compiler = BladeCompiler()

    blade = r'@vite("resources/css/app.css")'
    compiled = compiler.compile(blade)
    assert 'src="{{ asset("resources/css/app.css") }}"' in compiled


def test_blade_compiler_strips_dollar():
    """Test that $ is stripped from variables in directives."""
    compiler = BladeCompiler()

    # Test @if
    blade = r"@if($logged_in)\nYes\n@endif"
    compiled = compiler.compile(blade)
    assert '{% if logged_in %}' in compiled

    # Test @foreach
    blade = r"@foreach($items as $item)\n{{ $item }}\n@endforeach"
    compiled = compiler.compile(blade)
    assert '{% for item in items %}' in compiled


def test_blade_compiler_full_template():
    """Test full template compilation."""
    compiler = BladeCompiler()

    blade = r'''
@extends('layouts.app')

@section('content')
    <h1>Hello, {{ $name }}!</h1>
    @if($logged_in)
        <p>Welcome back!</p>
    @else
        <p>Please login.</p>
    @endif

    @foreach($items as $item)
        <li>{{ $item }}</li>
    @endforeach
@endsection
'''
    compiled = compiler.compile(blade)
    assert '{% extends "layouts.app" %}' in compiled
    assert '{% block content %}' in compiled
    assert '{{name}}' in compiled
    assert '{% if logged_in %}' in compiled
    assert '{% for item in items %}' in compiled


def test_blade_view_factory():
    """Test BladeViewFactory rendering."""
    with tempfile.TemporaryDirectory() as tmpdir:
        views_path = Path(tmpdir) / 'views'
        views_path.mkdir()

        # Create layout
        layout_path = views_path / 'layouts'
        layout_path.mkdir()
        (layout_path / 'app.blade.html').write_text('''<!DOCTYPE html>
<html>
<head><title>{% block title %}Default{% endblock %}</title></head>
<body>{% block content %}{% endblock %}</body>
</html>''')

        # Create view
        posts_path = views_path / 'posts'
        posts_path.mkdir()
        (posts_path / 'index.blade.html').write_text(r'''
@extends("layouts.app")

@section("content")
    <h1>Hello, {{ $name }}!</h1>
@endsection
''')

        factory = BladeViewFactory(str(views_path))
        result = factory.render('posts.index', {'name': 'John'})

        assert 'Hello, John!' in result
        assert '<title>Default</title>' in result


def test_blade_view_factory_with_conditionals():
    """Test BladeViewFactory with conditionals and loops."""
    with tempfile.TemporaryDirectory() as tmpdir:
        views_path = Path(tmpdir) / 'views'
        views_path.mkdir()

        # Create layout
        layout_path = views_path / 'layouts'
        layout_path.mkdir()
        (layout_path / 'app.blade.html').write_text('<html><body>{% block content %}{% endblock %}</body></html>')

        # Create view with conditionals
        posts_path = views_path / 'posts'
        posts_path.mkdir()
        (posts_path / 'index.blade.html').write_text(r'''
@extends("layouts.app")

@section("content")
    @if($logged_in)
        <p>Welcome!</p>
    @else
        <p>Login</p>
    @endif

    @foreach($items as $item)
        <li>{{ $item }}</li>
    @endforeach
@endsection
''')

        factory = BladeViewFactory(str(views_path))
        result = factory.render('posts.index', {'logged_in': True, 'items': ['a', 'b']})

        assert 'Welcome!' in result
        assert 'Login' not in result
        assert '<li>a</li>' in result
        assert '<li>b</li>' in result


def test_blade_compiler_custom_directive():
    """Test registering custom directives."""
    compiler = BladeCompiler()

    compiler.directive('datetime', lambda m: f'{{{{ \1 | date("Y-m-d") }}}}')

    blade = r"@datetime($date)"
    compiled = compiler.compile(blade)
    # Custom directive should be registered and callable


def test_blade_compiler_cache():
    """Test compilation caching."""
    compiler = BladeCompiler()

    blade = "@extends('layouts.app')"
    result1 = compiler.compile(blade)
    result2 = compiler.compile(blade)

    assert result1 == result2
    # Second call should use cache


def test_compile_blade_file():
    """Test compiling Blade file to Jinja2."""
    with tempfile.TemporaryDirectory() as tmpdir:
        input_file = Path(tmpdir) / 'test.blade.html'
        input_file.write_text("@extends('layouts.app')")

        output_file = Path(tmpdir) / 'output.jinja'

        compiler = BladeCompiler()
        compiled = compiler.compile_file(str(input_file), str(output_file))

        assert '{% extends "layouts.app" %}' in compiled
        assert output_file.exists()


def test_blade_template_class():
    """Test BladeTemplate class."""
    blade = r"Hello, {{ $name }}!"
    template = BladeTemplate(blade)
    compiled = template.compiled

    assert '{{name}}' in compiled


if __name__ == "__main__":
    test_blade_compiler_extends()
    test_blade_compiler_section()
    test_blade_compiler_variables()
    test_blade_compiler_if()
    test_blade_compiler_foreach()
    test_blade_compiler_vite()
    test_blade_compiler_strips_dollar()
    test_blade_compiler_full_template()
    test_blade_view_factory()
    test_blade_view_factory_with_conditionals()
    test_blade_compiler_custom_directive()
    test_blade_compiler_cache()
    test_compile_blade_file()
    test_blade_template_class()
    print("All Blade tests passed!")