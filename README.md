# mattermost-mcp
Mattermost MCP server

## Run
To run the Mattermost MCP server, you need:
- The server's URL (for example `http://chat.mydomain.com`)
- A Mattermost [personal access token](https://docs.mattermost.com/developers/integrate/reference/personal-access-token)


## Testing
To test the MCP server easily, run:
```shell
npx @modelcontextprotocol/inspector uv run mattermost-mcp
```

This opens a Web UI where you can pick tools to execute.
