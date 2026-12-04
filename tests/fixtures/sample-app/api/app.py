"""A tiny made-up API used to try say-once."""

from api.users import find_user


def handle(path):
    if path.startswith("/users/"):
        return find_user(path.rsplit("/", 1)[-1])
    return {"error": "not found"}
