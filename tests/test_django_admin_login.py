"""
Playwright tests for Django admin login.

These tests are intentionally simple and heavily commented so a QA team can
read and maintain them with minimal Python knowledge.
"""

from __future__ import annotations

import os
import re
import time

import pytest
from playwright.sync_api import Page, expect


# Base app URL. Example: http://localhost:8000
BASE_URL = os.getenv("DJANGO_BASE_URL", "http://localhost:8000").rstrip("/")

# Admin credentials should be provided through environment variables.
ADMIN_USERNAME = os.getenv("DJANGO_ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("DJANGO_ADMIN_PASSWORD")


def admin_login_url() -> str:
    """Return Django admin login page URL."""
    return f"{BASE_URL}/admin/login/"


def open_admin_login(page: Page) -> None:
    """Open Django admin login page and verify key elements are visible."""
    page.goto(admin_login_url())

    # Confirm we are on the admin login page.
    expect(page).to_have_url(re.compile(r".*/admin/login/.*"))

    # Confirm username, password and login button are visible.
    expect(page.locator("#id_username")).to_be_visible()
    expect(page.locator("#id_password")).to_be_visible()
    expect(page.get_by_role("button", name="Log in")).to_be_visible()


def submit_login(page: Page, username: str, password: str) -> None:
    """Fill login form and submit it."""
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="Log in").click()


def assert_login_failed(page: Page) -> None:
    """
    Verify failed login behavior.

    Django usually shows an 'errornote' with a message that includes:
    'Please enter the correct username and password...'
    """
    # We should remain on the login page.
    expect(page).to_have_url(re.compile(r".*/admin/login/.*"))

    # Error message should be visible with the expected text.
    error_note = page.locator(".errornote")
    expect(error_note).to_be_visible()
    expect(error_note).to_contain_text("Please enter the correct username and password")


@pytest.mark.smoke
def test_admin_can_log_in_successfully(page: Page) -> None:
    """
    Positive case:
    Admin user logs in and reaches the Django admin dashboard.
    """
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        pytest.skip("Set DJANGO_ADMIN_USERNAME and DJANGO_ADMIN_PASSWORD to run this test.")

    # 1) Open login page.
    open_admin_login(page)

    # 2) Log in with valid admin credentials.
    submit_login(page, ADMIN_USERNAME, ADMIN_PASSWORD)

    # 3) Confirm we were redirected to admin dashboard.
    expect(page).not_to_have_url(re.compile(r".*/admin/login/.*"))
    expect(page).to_have_url(re.compile(r".*/admin/.*"))

    # 4) Confirm a dashboard element exists.
    expect(page.get_by_role("link", name="Log out")).to_be_visible()


def test_admin_login_fails_with_invalid_password(page: Page) -> None:
    """
    Negative case:
    Existing admin username + wrong password should fail.
    """
    if not ADMIN_USERNAME:
        pytest.skip("Set DJANGO_ADMIN_USERNAME to run this test.")

    # 1) Open login page.
    open_admin_login(page)

    # 2) Use correct username with an intentionally wrong password.
    submit_login(page, ADMIN_USERNAME, "definitely-wrong-password")

    # 3) Verify login failure message and URL.
    assert_login_failed(page)


def test_admin_login_fails_with_unknown_username(page: Page) -> None:
    """
    Negative case:
    Unknown username + any password should fail.
    """
    # 1) Open login page.
    open_admin_login(page)

    # 2) Use a username that should not exist.
    unknown_username = f"qa-user-not-found-{int(time.time())}"
    submit_login(page, unknown_username, "some-password")

    # 3) Verify login failure message and URL.
    assert_login_failed(page)
