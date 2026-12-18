from laravelpy_core import Application

def create_application() -> Application:
    app = Application()
    app.instance("config", {"app": {"name": "LaravelPy"}})
    return app

application = create_application()
