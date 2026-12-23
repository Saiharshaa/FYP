"""Tests marked `linux` run code in the network-namespace sandbox, which refuses to start on any other system.
They are skipped there. CI runs every one of them on Linux for each pull request."""
import sys

import pytest


def pytest_collection_modifyitems(items):
    if sys.platform == "linux":
        return
    skip = pytest.mark.skip(reason="needs the Linux sandbox; runs in CI")
    for item in items:
        if item.get_closest_marker("linux"):
            item.add_marker(skip)
