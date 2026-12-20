"""A demo user with two client tokens in a fresh thalamus.db (the tokens are thrown away)."""
import sys
from pathlib import Path

from thalamus.core.access import Rights
from thalamus.core.config import ALL
from thalamus.core.userdb import User, UserDb

db = UserDb(Path(sys.argv[1]))
db.save_user(User(name="demo", rights=Rights(read=(ALL,))))
db.add_token("demo", "laptop", "claude_code", None)
db.add_token("demo", "desktop", "claude_desktop", None)
db.close()
print("demo user with 2 tokens")
