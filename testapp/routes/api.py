from laravelpy_core import Route

Route.get("/api/health", lambda: {"status": "ok"})
