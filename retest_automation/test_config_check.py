"""Check config loading."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from conftest import load_config, has_real_credentials

config = load_config()
print(f"Config loaded: {bool(config)}")
print(f"Accounts: {list(config.get('accounts', {}).keys())}")
print(f"Authorized: {config.get('accounts', {}).get('authorized', {})}")
print(f"has_real_credentials: {has_real_credentials(config)}")
