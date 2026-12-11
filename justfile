fmt:
    uv run ruff check --fix

lint:
    uv run pyright

run:
    uv run mattermost-mcp
