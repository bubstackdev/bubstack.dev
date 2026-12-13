---
roles: planner, builder
from: job-50
---

# Copy items from sibling repos: use the quoted text, never read those repos

For midi-me/, renaml/ or face-hugger/ copy items, don't read or run git in the source repo. Agents work only in their own worktree, and the planner was parked as stopped-by-policy for trying. Make the edits exactly as the item quotes them, change nothing else, and name the source commit from the item in the PR. Zak's session compares the files against the source before approval.
