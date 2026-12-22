"""Calls the API in the browser, without a server (loaded by worker.mjs)."""

from typing import Any

import starlette.concurrency


async def _run_inline(func: Any, *args: Any, **kwargs: Any) -> Any:
    return func(*args, **kwargs)


# WebAssembly has no threads: synchronous endpoints run in place. FastAPI reads
# this function when it is imported, hence the import order.
starlette.concurrency.run_in_threadpool = _run_inline

from elec_api.main import app  # noqa: E402


async def call(method: str, path: str, body: str) -> tuple[int, str]:
    sent: dict[str, Any] = {"status": 500, "body": b""}
    raw = body.encode()
    path, _, query = path.partition("?")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "root_path": "",
        "headers": [(b"host", b"localhost"), (b"content-type", b"application/json")],
        "client": None,
        "server": ("localhost", 80),
        "state": {},
    }

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        if message["type"] == "http.response.start":
            sent["status"] = message["status"]
        elif message["type"] == "http.response.body":
            sent["body"] += message.get("body", b"")

    await app(scope, receive, send)
    return sent["status"], sent["body"].decode()
