"""Links to issues use the site's own address when the API is behind a gateway."""

from __future__ import annotations

import dataclasses
from unittest.mock import MagicMock

import pytest

from mcp_atlassian.jira import JiraFetcher

GATEWAY = "https://api.atlassian.com/ex/jira/cloud-id"
SITE = "https://test.atlassian.net"
ISSUE_LINK = f"{SITE}/browse/PROJ-123"
FOUND = {
    "issues": [{"id": "1", "key": "PROJ-123", "fields": {"summary": "s"}}],
    "total": 1,
    "startAt": 0,
    "maxResults": 50,
}


@pytest.fixture
def gateway_config(jira_config_factory):
    return jira_config_factory(url=GATEWAY, site_url=SITE)


@pytest.fixture
def fetcher(gateway_config) -> JiraFetcher:
    fetcher = JiraFetcher(config=gateway_config)
    fetcher.jira = MagicMock()
    return fetcher


def test_cloud_search_results_link_to_the_site(fetcher):
    assert fetcher.config.is_cloud
    fetcher.jira.post.return_value = FOUND

    result = fetcher.search_issues("project = PROJ")

    assert [issue.browse_url for issue in result.issues] == [ISSUE_LINK]


def test_server_search_results_link_to_the_site(jira_config_factory):
    fetcher = JiraFetcher(
        config=jira_config_factory(url="https://proxy.example.test/jira", site_url=SITE)
    )
    assert not fetcher.config.is_cloud
    fetcher.jira = MagicMock()
    fetcher.jira.jql.return_value = FOUND

    result = fetcher.search_issues("project = PROJ")

    assert [issue.browse_url for issue in result.issues] == [ISSUE_LINK]


def test_board_issues_link_to_the_site(fetcher):
    fetcher.jira.get_issues_for_board.return_value = FOUND

    result = fetcher.get_board_issues("5983", "project = PROJ")

    assert [issue.browse_url for issue in result.issues] == [ISSUE_LINK]


def test_search_results_link_to_a_site_address_with_a_trailing_slash(
    jira_config_factory,
):
    fetcher = JiraFetcher(config=jira_config_factory(url=GATEWAY, site_url=f"{SITE}/"))
    fetcher.jira = MagicMock()
    fetcher.jira.post.return_value = FOUND

    result = fetcher.search_issues("project = PROJ")

    assert [issue.browse_url for issue in result.issues] == [ISSUE_LINK]


def test_an_issue_links_to_the_site(fetcher):
    fetcher.jira.get_issue.return_value = FOUND["issues"][0]

    assert fetcher.get_issue("PROJ-123").browse_url == ISSUE_LINK


def test_issues_created_together_link_to_the_site(fetcher):
    fetcher.jira.create_issues.return_value = {"issues": [{"key": "PROJ-123"}]}
    fetcher.jira.get_issue.return_value = FOUND["issues"][0]

    created = fetcher.batch_create_issues(
        [{"project_key": "PROJ", "summary": "s", "issue_type": "Task"}]
    )

    assert [issue.browse_url for issue in created] == [ISSUE_LINK]


def test_issue_smart_links_read_back_link_to_the_site(fetcher):
    text = f"[PROJ-123|{ISSUE_LINK}|smart-link]"

    assert fetcher.preprocessor.clean_jira_text(text) == f"[PROJ-123]({ISSUE_LINK})"


def test_per_user_config_keeps_the_site(gateway_config):
    user_config = dataclasses.replace(gateway_config, username="someone_else")

    assert user_config.url == GATEWAY
    assert user_config.site_url == SITE
