"""Run the shop's own account-deletion code for one user, inside the shop's runtime.

This is the call Oscar's ProfileDeleteView makes (`self.request.user.delete()`,
src/oscar/apps/customer/views.py:372), with whatever signal receivers the current
worktree code registers. Usage: `python -m erasureproof.world.erase <user_id>`.
"""

import json
import sys

import django

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402


def main(user_id: int) -> None:
    User = get_user_model()
    user = User.objects.filter(id=user_id).first()
    if user is None:
        print(json.dumps({"status": "already_absent", "user_id": user_id}))
        return
    deleted, per_model = user.delete()
    print(json.dumps({"status": "deleted", "user_id": user_id, "rows_deleted": deleted, "per_model": per_model}))


if __name__ == "__main__":
    main(int(sys.argv[1]))
