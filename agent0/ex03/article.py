"""
Exercise 03 — Front Page

Generates serious and satirical articles using two Groq API calls.
Displays both articles in a newspaper-style layout.
"""

import os
import sys
import json
import html
import re
import urllib.request
import urllib.error
from pathlib import Path
from datetime import date


GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
TEMPERATURE = 0.7
MAX_TOKENS = 1200
HTML_OUTPUT_FILE = "index.html"


# Journalist persona from SKILLS.md
SYSTEM_PROMPT = """
You are Abdullah Athamneh, a journalist specializing in technology
and artificial intelligence for Tech Daily.

Your writing style is clear, precise, analytical, and engaging.
You explain complex technologies clearly to readers.

Use only the event information provided by the user.
Do not ask questions or request more details.
Do not invent statistics, real people, events, or real quotes.

If a closing quote is needed, create a clearly labeled illustrative
fictional quote from a generic person involved in the event.
"""


EVENT = """
Artificial intelligence is changing the world of technology.
Many companies are using AI to improve their services and make work easier.
However, some people are worried about job losses and the future of human
workers. Experts are discussing how to use AI responsibly while protecting
people's jobs.
"""


USER_PROMPT_SERIOUS = f"""
Write a complete breaking news article for Tech Daily about this event:

{EVENT}

The article must contain:
1. A punchy, specific headline.
2. An introduction of 2 to 3 sentences that hooks the reader.
3. A body of 3 to 4 short paragraphs.
4. A closing quote introduced naturally.

Cover the adoption of AI, its benefits for companies, concerns about
job losses, and the importance of responsible AI.

Write in a serious, clear, precise, analytical, and engaging
journalistic style.

Use only the facts provided. Do not invent statistics, companies,
named experts, or real events.

OUTPUT FORMAT:
- Return plain text only. No Markdown.
- Do not use labels such as Headline, Introduction, or Body.
- The first paragraph must be the headline.
- Put a blank line after the headline.
- Write the introduction in one paragraph.
- Write 3 to 4 short body paragraphs.
- Put the closing quote naturally in the final paragraph.
- Separate paragraphs with blank lines.
- Do not include any explanation outside the article.
"""


USER_PROMPT_SATIRICAL = f"""
Write the same breaking news story for the satirical section
of Tech Daily.

Event and facts:
{EVENT}

The article must contain:
1. A punchy, specific satirical headline.
2. An introduction of 2 to 3 sentences.
3. A body of 3 to 4 short paragraphs.
4. A closing quote introduced naturally.

Keep exactly the same facts and main message as the serious article.

Use dry, deadpan satire. Use subtle irony and witty observations
about companies celebrating AI efficiency while workers worry
about losing their jobs.

Do not turn the article into a comedy sketch.
Do not invent statistics, real people, companies, or events.

OUTPUT FORMAT:
- Return plain text only. No Markdown.
- Do not use labels such as Headline, Introduction, or Body.
- The first paragraph must be the headline.
- Put a blank line after the headline.
- Write the introduction in one paragraph.
- Write 3 to 4 short body paragraphs.
- Put the closing quote naturally in the final paragraph.
- Separate paragraphs with blank lines.
- Do not include any explanation outside the article.
"""


def load_env():
    """Load the .env file."""
    script_dir = Path(__file__).resolve().parent
    candidates = [script_dir / ".env", script_dir.parent / ".env"]

    for env_file in candidates:
        if env_file.is_file():
            with env_file.open("r", encoding="utf-8") as file:
                for line in file:
                    line = line.strip()

                    if not line or line.startswith("#") or "=" not in line:
                        continue

                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip())

            return

    print("[ERROR] .env file not found.")
    print("Add GROQ_API_KEY=your_actual_key to your .env file.")
    sys.exit(1)


def get_api_key():
    """Get the Groq API key."""
    key = os.environ.get("GROQ_API_KEY", "").strip()

    if not key or key == "your_key_here":
        print("[ERROR] Set your real GROQ_API_KEY in .env.")
        sys.exit(1)

    return key


def call_ai(system_prompt, user_prompt):
    """Make one API call and return the generated article."""
    payload = json.dumps({
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt.strip()
            },
            {
                "role": "user",
                "content": user_prompt.strip()
            }
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS
    }).encode("utf-8")

    request = urllib.request.Request(
        GROQ_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {get_api_key()}",
            "Content-Type": "application/json",
            "User-Agent": "python-urllib/3"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print(f"[ERROR] Groq returned HTTP {error.code}.")
        print(details)
        sys.exit(1)

    except urllib.error.URLError as error:
        print("[ERROR] Could not connect to Groq.")
        print(error.reason)
        sys.exit(1)

    except (KeyError, IndexError, json.JSONDecodeError) as error:
        print("[ERROR] Could not read the AI response.")
        print(error)
        sys.exit(1)


def clean_text(text):
    """Remove Markdown formatting and unnecessary labels."""
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"__(.*?)__", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.*?)\*(?!\*)", r"\1", text)
    text = text.strip()

    labels = [
        "Headline",
        "Title",
        "Introduction",
        "Intro",
        "Body",
        "Closing Quote",
    ]

    for label in labels:
        if text.lower() == label.lower():
            return ""

        text = re.sub(
            rf"^{re.escape(label)}\s*:\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

    return text.strip()


def article_to_html(article):
    """Convert the generated article into a headline and paragraphs."""
    blocks = re.split(r"\n\s*\n", article.strip())

    headline = ""
    paragraphs = []

    for block in blocks:
        lines = block.splitlines()
        cleaned_lines = []

        for line in lines:
            line = clean_text(line)

            if line:
                cleaned_lines.append(line)

        text = " ".join(cleaned_lines).strip()

        if not text:
            continue

        if not headline:
            headline = text
        else:
            paragraphs.append(
                f"<p>{html.escape(text)}</p>"
            )

    headline_html = (
        f"<h2>{html.escape(headline)}</h2>"
        if headline else ""
    )

    return headline_html + "\n".join(paragraphs)


def write_html(serious_article, satirical_article):
    """Generate the newspaper-style index.html page."""
    serious_html = article_to_html(serious_article)
    satirical_html = article_to_html(satirical_article)

    today = date.today()
    formatted_date = today.strftime("%A, %d %B %Y")
    iso_date = today.isoformat()

    template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>The Newsroom</title>
    <link rel="stylesheet" href="style.css">

    <style>
        .container {{
            max-width: 1100px;
        }}

        .articles {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 1.5rem;
        }}

        .edition-name {{
            font-size: 0.7rem;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #777;
            font-weight: 700;
            margin-bottom: 0.8rem;
        }}

        .article-body h2 {{
            font-size: 1.3rem;
            line-height: 1.5;
            font-weight: 500;
            margin-bottom: 2rem;
        }}

        @media (max-width: 800px) {{
            .articles {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>

<body>

    <header class="site-header">
        <div class="header-inner">
            <h1 class="publication-name">The Newsroom</h1>
            <p class="publication-tagline">
                Powered by prompts. Written by you.
            </p>
        </div>
    </header>

    <main class="container">

        <div class="articles">

            <article class="article-card">

                <div class="article-meta">
                    <span class="article-section">Breaking News</span>
                    <time class="article-date" datetime="{iso_date}">
                        {formatted_date}
                    </time>
                </div>

                <p class="edition-name">Serious Edition</p>

                <div class="article-body">
                    {serious_html}
                </div>

            </article>


            <article class="article-card">

                <div class="article-meta">
                    <span class="article-section">Satirical Section</span>
                    <time class="article-date" datetime="{iso_date}">
                        {formatted_date}
                    </time>
                </div>

                <p class="edition-name">Satirical Edition</p>

                <div class="article-body">
                    {satirical_html}
                </div>

            </article>

        </div>

    </main>

    <footer class="site-footer">
        Tech Daily — The Newsroom
    </footer>

</body>
</html>
"""

    with open(HTML_OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write(template)

    print(f"Both editions saved to {HTML_OUTPUT_FILE}.")


if __name__ == "__main__":
    load_env()

    print("Generating serious edition (API call 1 of 2)...")
    serious_result = call_ai(SYSTEM_PROMPT, USER_PROMPT_SERIOUS)

    print("Generating satirical edition (API call 2 of 2)...")
    satirical_result = call_ai(SYSTEM_PROMPT, USER_PROMPT_SATIRICAL)

    write_html(serious_result, satirical_result)

    print("Open index.html in your browser.")