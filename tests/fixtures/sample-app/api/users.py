USERS = {"1": {"id": "1", "name": "Ada"}, "2": {"id": "2", "name": "Linus"}}


def find_user(user_id):
    return USERS.get(user_id, {"error": "no such user"})
