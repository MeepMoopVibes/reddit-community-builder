import os

from dotenv import load_dotenv
from praw import Reddit
from prawcore.exceptions import ResponseException

load_dotenv()


def masked(value: str | None) -> str:
    if not value:
        return "<missing>"
    return f"<set: {len(value)} chars>"


def main() -> int:
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    user_agent = os.getenv("REDDIT_USER_AGENT")

    print("REDDIT_CLIENT_ID:", masked(client_id))
    print("REDDIT_CLIENT_SECRET:", masked(client_secret))
    print("REDDIT_USER_AGENT:", masked(user_agent))

    if not all([client_id, client_secret, user_agent]):
        print("Missing required Reddit variables in .env")
        return 1

    reddit = Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
        check_for_updates=False,
    )
    try:
        _ = reddit.subreddit("solotravel").hot(limit=1)
        # Force one network read to validate credentials.
        next(iter(_), None)
    except ResponseException as exc:
        print("Reddit auth test failed.")
        print(f"Details: {exc}")
        return 1

    print("Reddit auth test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
