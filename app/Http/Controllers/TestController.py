"""Resource controller for Test."""

from laravelpy_core import Controller
from laravelpy_core import Request, Response
from app.Models.Test import Test


class TestController(Controller):
    """Test resource controller."""

    def index(self, request: Request) -> Response:
        """Display a listing of the resource."""
        items = Test.all()
        return Response([item.to_dict() for item in items])

    def create(self, request: Request) -> Response:
        """Show the form for creating a new resource."""
        return Response("Create form")

    def store(self, request: Request) -> Response:
        """Store a newly created resource."""
        item = Test.create(request.all())
        return Response(item.to_dict(), status=201)

    def show(self, request: Request, id: int) -> Response:
        """Display the specified resource."""
        item = Test.find(id)
        if not item:
            return Response("Not found", status=404)
        return Response(item.to_dict())

    def edit(self, request: Request, id: int) -> Response:
        """Show the form for editing the specified resource."""
        item = Test.find(id)
        if not item:
            return Response("Not found", status=404)
        return Response(f"Edit form for <built-in function id>")

    def update(self, request: Request, id: int) -> Response:
        """Update the specified resource."""
        item = Test.find(id)
        if not item:
            return Response("Not found", status=404)
        item.update(request.all())
        return Response(item.to_dict())

    def destroy(self, request: Request, id: int) -> Response:
        """Remove the specified resource."""
        item = Test.find(id)
        if not item:
            return Response("Not found", status=404)
        item.delete()
        return Response(status=204)
