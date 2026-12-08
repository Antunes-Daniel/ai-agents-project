"""The memory store, exposed over MCP. TODO 4 and 5.

    python mcp_server.py            # serves on 8000
    PORT=8001 python mcp_server.py  # a second instance, same store

Targets MCP specification revision 2026-07-28. Every place this file relies
on that revision carries the date in a comment, because the protocol runs a
twelve month deprecation policy and a file without a date is a file nobody
can safely re-check.
"""

from __future__ import annotations

import asyncio
import os

from memory import MemoryStore

try:
    from mcp.server import MCPServer   # revision 2026-07-28. SDK v1 had FastMCP.
except ImportError as exc:             # noqa: BLE001
    raise SystemExit(
        "Could not import MCPServer from mcp.server.\n"
        "The stable v1 line has no MCPServer class, so an unpinned install\n"
        "resolves to something that cannot run this file. Install the pin:\n"
        "    pip install --pre 'mcp==2.0.0rc1'\n"
    ) from exc


app = MCPServer("memory-desk")


# --------------------------------------------------------------------------
# TODO 4. The memory tools, over the wire.
# --------------------------------------------------------------------------
#
# These are the same three methods you wrote in block 1. What is new is that
# the description is now an interface contract for a model that is not in
# this process, which is the same lesson as week 4's tool schemas one layer
# further out.
#
# The store is loaded per call rather than held in a module global. That
# looks wasteful and it is the point: two server instances share one file, so
# each call reads the current state rather than a copy it cached at startup.
# A server that caches the store in memory is a server with session state
# hiding inside it, whatever the protocol says.

@app.tool()
def remember(subject: str, kind: str, fact: str) -> str:
    """Remember one fact about a subject and return a handle for it.

    Use this for any factual statement you want to recall later: a resident's
    address, a fee, a deadline, a form number. Do NOT use it for arithmetic
    or for answering a question directly; it stores, it does not compute.
    Returns a handle string you pass to recall to read the fact back.
    An empty result means nothing was stored under this subject yet.
    """
    store = MemoryStore.load()
    return store.write(subject=subject, kind=kind, text=fact)


@app.tool()
def recall(subject: str, query: str, k: int = 3) -> list[str]:
    """Return at most k remembered facts about ONE subject, ranked by keyword
    overlap with the query.

    Scope is one subject only: pass the resident's name or the case id, never
    a wildcard. Returns a list of fact strings, possibly empty when nothing
    matches. Do not use this to list every subject in the store.
    """
    store = MemoryStore.load()
    return store.search(subject=subject, query=query, k=k)


@app.tool()
def forget(handle: str) -> bool:
    """Hard-delete a stored fact by its handle.

    Pass the handle returned by remember. Returns True if the fact existed
    and was deleted, False otherwise. Deleting a fact does not un-say
    anything already written into a running conversation.
    """
    store = MemoryStore.load()
    return store.forget(handle=handle)


@app.tool()
def open_case(subject: str) -> str:
    """Mint an explicit handle for a piece of ongoing state.

    Pass a subject (a resident's name or a case id). Returns a handle string
    that you pass to every later call about the same matter instead of
    repeating the subject. The server remembers nothing between calls; the
    handle is the state.
    """
    store = MemoryStore.load()
    return store.open_case(subject=subject)


@app.tool()
def case_subject(handle: str) -> str | None:
    """Look up the subject behind a case handle.

    Pass the handle returned by open_case. Returns the subject string, or
    None if the handle is unknown. Use this to verify a handle before acting
    on it.
    """
    store = MemoryStore.load()
    return store.subject_of(handle=handle)



if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"MCP revision 2026-07-28, streamable HTTP, stateless")
    print(f"http://127.0.0.1:{port}/mcp")
    # stateless_http=True is the 2026-07-28 core: no initialize handshake,
    # no Mcp-Session-Id, every request self-describing. Leaving it off puts
    # the server back on the old session-based model, and 02_stateless.py
    # shows you the difference at the wire.
    asyncio.run(app.run_streamable_http_async(
        host="127.0.0.1", port=port, stateless_http=True))
