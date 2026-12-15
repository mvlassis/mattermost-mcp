# Mattermost MCP server

## Run
Required:
- `MATTERMOST_URL`: The server's URL (for example `http://chat.mydomain.com`)
- `MATTERMOST_TOKEN`: A Mattermost [personal access token](https://docs.mattermost.com/developers/integrate/reference/personal-access-token)

Optional:
- `MATTERMOST_TIMEZONE`: IANA timezone name used for timestamps (for example `Europe/Athens`). Defaults to `UTC`.

You can provide them as environment variables, or define them in the `.env` file of the project's root directory.

## Install

For [pi](https://pi.dev/), run:
```shell
CURRENT_DIRECTORY=$(pwd)
pi mcp add mattermost \
   --env MATTERMOST_URL=https://chat.canonical.com \
   --env MATTERMOST_TOKEN='${MATTERMOST_TOKEN}' \
   --env MATTERMOST_TIMEZONE=Europe/Athens \
   -- uv run --directory ${CURRENT_DIRECTORY} mattermost-mcp
```

## Testing
To test the MCP server easily, run:
```shell
npx @modelcontextprotocol/inspector uv run mattermost-mcp
```

This opens a Web UI where you can pick tools to execute.
