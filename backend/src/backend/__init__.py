def main() -> None:
    """Start the API server: `uv run backend`."""
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
