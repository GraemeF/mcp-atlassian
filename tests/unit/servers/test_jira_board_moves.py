"""Tools that move issues onto a board and back to the board's backlog."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastmcp import Client
from fastmcp.client import FastMCPTransport

from mcp_atlassian.jira import JiraFetcher
from mcp_atlassian.servers.jira import jira_mcp


@pytest.fixture
def fetcher() -> Iterator[MagicMock]:
    fetcher = MagicMock(spec=JiraFetcher)
    fetcher.config = MagicMock(projects_filter=None)
    get_fetcher = AsyncMock(return_value=fetcher)
    with (
        patch("mcp_atlassian.servers.jira.get_jira_fetcher", get_fetcher),
        patch("mcp_atlassian.servers.jira_board_moves.get_jira_fetcher", get_fetcher),
    ):
        yield fetcher


async def _call(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    async with Client(transport=FastMCPTransport(jira_mcp)) as client:
        response = await client.call_tool(tool, arguments)
    return json.loads(response.content[0].text)


@pytest.mark.anyio
async def test_move_issues_to_board(fetcher: MagicMock) -> None:
    content = await _call(
        "move_issues_to_board", {"board_id": "5983", "issue_keys": "TEST-1, TEST-2,,"}
    )

    assert content == {
        "message": "Successfully moved 2 issue(s) to board",
        "board_id": "5983",
        "issue_keys": ["TEST-1", "TEST-2"],
    }
    fetcher.move_issues_to_board.assert_called_once_with("5983", ["TEST-1", "TEST-2"])


@pytest.mark.anyio
async def test_move_issues_to_the_backlog_of_a_board(fetcher: MagicMock) -> None:
    content = await _call(
        "move_issues_to_backlog", {"board_id": "5983", "issue_keys": "TEST-1, TEST-2,,"}
    )

    assert content == {
        "message": "Successfully moved 2 issue(s) to backlog",
        "board_id": "5983",
        "issue_keys": ["TEST-1", "TEST-2"],
    }
    fetcher.move_issues_to_backlog.assert_called_once_with(
        ["TEST-1", "TEST-2"], board_id="5983"
    )


@pytest.mark.anyio
@pytest.mark.parametrize("tool", ["move_issues_to_board", "move_issues_to_backlog"])
async def test_board_moves_leave_the_event_loop_free(
    fetcher: MagicMock, tool: str
) -> None:
    called_on: list[int] = []
    getattr(fetcher, tool).side_effect = lambda *_, **__: called_on.append(
        threading.get_ident()
    )

    await _call(tool, {"board_id": "5983", "issue_keys": "TEST-1"})

    assert len(called_on) == 1
    assert called_on[0] != threading.get_ident()
