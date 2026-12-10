from app import app
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.wrappers import Response

app.config.update(
    SESSION_COOKIE_NAME="bench_bolt_session",
    SESSION_COOKIE_PATH="/bench-and-bolt",
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

application = DispatcherMiddleware(
    Response("Not found", status=404),
    {"/bench-and-bolt": app}
)
