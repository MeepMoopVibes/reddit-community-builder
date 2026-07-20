# Reddit Insights

Generate a travel-companion trend digest from `r/solotravel`, summarize it with OpenAI, and optionally append the output to a Notion page.

## Setup

1. Create/activate your virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Ensure `.env` includes:

- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USER_AGENT`
- `OPENAI_API_KEY`
- `NOTION_TOKEN` (only needed when writing to Notion)
- `NOTION_PAGE_ID` (only needed when writing to Notion)
- `OPENAI_MODEL` (optional, defaults to `gpt-4o-mini`)

Quick credential test:

```bash
python reddit_test.py
```

## Usage

Dry run (fetches and filters Reddit posts only):

```bash
python reddit_insights.py --dry-run
```

Skip Notion write but still generate summary:

```bash
python reddit_insights.py --skip-notion
```

Full run (Reddit + OpenAI + Notion):

```bash
python reddit_insights.py
```

If you get a Reddit `401` error, re-check your Reddit app credentials and `REDDIT_USER_AGENT`.

Optional flags:

- `--subreddit solotravel`
- `--limit 25`
- `--model gpt-4o-mini`
