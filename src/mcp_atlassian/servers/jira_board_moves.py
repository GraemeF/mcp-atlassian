"""Moves of issues between a Jira board and that board's backlog."""

import asyncio
import json

from fastmcp import Context

from mcp_atlassian.servers.dependencies import get_jira_fetcher


async def move_to_board(ctx: Context, board_id: str, issue_keys: str) -> str:
    """Move comma-separated issues from the backlog onto a board."""
    jira = await get_jira_fetcher(ctx)
    keys = _split_keys(issue_keys)
    await asyncio.to_thread(jira.move_issues_to_board, board_id, keys)
    return _moved("board", board_id, keys)


async def move_to_backlog(ctx: Context, board_id: str, issue_keys: str) -> str:
    """Move comma-separated issues off a board into its backlog."""
    jira = await get_jira_fetcher(ctx)
    keys = _split_keys(issue_keys)
    await asyncio.to_thread(jira.move_issues_to_backlog, keys, board_id=board_id)
    return _moved("backlog", board_id, keys)


def _split_keys(issue_keys: str) -> list[str]:
    return [key.strip() for key in issue_keys.split(",") if key.strip()]


def _moved(destination: str, board_id: str, keys: list[str]) -> str:
    result = {
        "message": f"Successfully moved {len(keys)} issue(s) to {destination}",
        "board_id": board_id,
        "issue_keys": keys,
    }
    return json.dumps(result, indent=2, ensure_ascii=False)
