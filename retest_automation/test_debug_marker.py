"""Debug requires_auth marker."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from conftest import requires_auth, has_real_credentials, load_config

config = load_config()
creds = has_real_credentials(config)
print(f"has_real_credentials(config) = {creds}")

# Check what the marker evaluates to
import pytest
marker_eval = not has_real_credentials(load_config())
print(f"skipif condition (not has_real_credentials(load_config())) = {marker_eval}")
print(f"Test should be skipped: {marker_eval}")

# Check the decorator
print(f"\nrequires_auth = {requires_auth}")
print(f"requires_auth.args = {requires_auth.args}")
print(f"requires_auth.kwargs = {requires_auth.kwargs}")
