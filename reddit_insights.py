import argparse
import os
from datetime import datetime
from textwrap import wrap

import praw
from dotenv import load_dotenv
from notion_client import Client as NotionClient
from openai import OpenAI
from prawcore.exceptions import ResponseException

load_dotenv()

DEFAULT_KEYWORDS = [
    "meetup",
    "travel buddy",
    "companions",
    "connect",
    "travel together",
    "group trip",
]


def require_env_vars(keys: list[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    missing: list[str] = []
    for key in keys:
        value = os.getenv(key)
        if not value:
            missing.append(key)
        else:
            values[key] = value
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Missing required environment variable(s): {joined}")
    return values


def get_reddit_posts(
    client_id: str,
    client_secret: str,
    user_agent: str,
    subreddit_name: str,
    post_limit: int,
    keywords: list[str],
) -> list[str]:
    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
        check_for_updates=False,
    )
    posts = reddit.subreddit(subreddit_name).hot(limit=post_limit)
    lower_keywords = [k.lower() for k in keywords]

    filtered_text_blocks: list[str] = []
    for post in posts:
        haystack = f"{post.title} {post.selftext}".lower()
        if any(keyword in haystack for keyword in lower_keywords):
            filtered_text_blocks.append(f"Title: {post.title}\n{post.selftext}\n")
    return filtered_text_blocks


def summarize_posts(openai_api_key: str, model: str, post_text: str) -> str:
    client = OpenAI(api_key=openai_api_key)
    prompt = f"""
Here are Reddit posts from r/solotravel filtered around meeting people and finding travel companions.
Summarize what people are saying about:
- How they find travel buddies
- What platforms or tools they use (e.g., Reddit, Facebook, apps)
- Any risks, tips, or success stories around this
- Community reactions or support around meeting others

Be detailed, use bullet points, and surface any trends or interesting behaviors.

{post_text}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful travel insights summarizer."},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content
    return content or "No summary returned."


def append_to_notion(summary: str, notion_token: str, notion_page_id: str) -> None:
    notion = NotionClient(auth=notion_token)
    timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    blocks = [
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Summary for {timestamp}"}}
                ]
            },
        }
    ]

    for chunk in wrap(summary, width=2000):
        blocks.append(
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": chunk}}]
                },
            }
        )

    notion.blocks.children.append(block_id=notion_page_id, children=blocks)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate travel-buddy insights from Reddit and optionally write to Notion."
    )
    parser.add_argument("--subreddit", default="solotravel")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-notion", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    required = require_env_vars(
        [
            "REDDIT_CLIENT_ID",
            "REDDIT_CLIENT_SECRET",
            "REDDIT_USER_AGENT",
            "OPENAI_API_KEY",
        ]
    )

    filtered_posts = get_reddit_posts(
        client_id=required["REDDIT_CLIENT_ID"],
        client_secret=required["REDDIT_CLIENT_SECRET"],
        user_agent=required["REDDIT_USER_AGENT"],
        subreddit_name=args.subreddit,
        post_limit=args.limit,
        keywords=DEFAULT_KEYWORDS,
    )

    if not filtered_posts:
        print("No matching posts found for the configured keywords.")
        return 0

    all_text = "\n".join(filtered_posts)
    if args.dry_run:
        print("Dry run: fetched matching posts and skipped OpenAI/Notion calls.")
        print(f"Matched posts: {len(filtered_posts)}")
        return 0

    summary = summarize_posts(
        openai_api_key=required["OPENAI_API_KEY"],
        model=args.model,
        post_text=all_text,
    )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"\n===== r/{args.subreddit} Weekly Digest ({timestamp}) =====\n")
    print(summary)

    if args.skip_notion:
        print("\nSkipped Notion write (--skip-notion enabled).")
        return 0

    notion_values = require_env_vars(["NOTION_TOKEN", "NOTION_PAGE_ID"])
    append_to_notion(
        summary=summary,
        notion_token=notion_values["NOTION_TOKEN"],
        notion_page_id=notion_values["NOTION_PAGE_ID"],
    )
    print("\nSummary appended to Notion.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ResponseException as exc:
        print(
            "Error: Reddit authentication failed (401). Check REDDIT_CLIENT_ID, "
            "REDDIT_CLIENT_SECRET, and REDDIT_USER_AGENT in your .env file."
        )
        print(f"Details: {exc}")
        raise SystemExit(1)
    except Exception as exc:
        print(f"Error: {exc}")
        raise SystemExit(1)
