import re
import sys
import os
import subprocess

# Define a regex pattern for the commit message format
COMMIT_MSG_FORMAT = r"^(feat|fix|docs|rebase|refactor|test): .{1,150}"

# Read the commit message
with open(sys.argv[1], 'r') as f:
    commit_msg = f.read().strip()

# Check if the commit message matches the format
if not re.match(COMMIT_MSG_FORMAT, commit_msg, re.IGNORECASE):
    print("Error: Commit message does not follow the template.")
    print("Please follow the template: <type>: <short summary>")
    print("Allowed types: feat, fix, docs, style, refactor, test, chore")
    sys.exit(1)