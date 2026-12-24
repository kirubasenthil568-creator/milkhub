"""
E2E Playwright Test Fixtures and Setup for Milk Hub ERP
Provides isolated browser contexts for Admin and Farmer dashboards.
"""
import os
import time
import pytest
from playwright.sync_api import sync_playwright

BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:5000")

@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p

@pytest.fixture(scope="session")
def browser(playwright_instance):
    # Launched with headed=False by default for headless CI/pytest,
    # or headed=True when invoked with --headed
    browser = playwright_instance.chromium.launch(headless=True)
    yield browser
    browser.close()

@pytest.fixture
def admin_context(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    yield ctx
    ctx.close()

@pytest.fixture
def farmer_context(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    yield ctx
    ctx.close()
