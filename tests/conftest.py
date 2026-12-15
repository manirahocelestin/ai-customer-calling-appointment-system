"""Keep backend unit tests on a disposable, never-connected database URL."""
import os

# Importing the production database module creates an engine but does not connect.
# Supplying a test-only URL prevents tests from inheriting local credentials.
os.environ["DATABASE_URL"] = "postgresql+psycopg://unit_test:unit_test@127.0.0.1/unit_test"
