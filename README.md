# whorunsit

Who runs this company? Give it a website. It names the person, says how sure it is, and shows the page and the words that
say so.

```
$ whorunsit acme-pumps.com
Ann Lee, Founder & CEO
  https://acme-pumps.com/about: "Ann Lee | Founder & CEO"
  sure. 0.0526 cents, 4.8 seconds.
```

(Company and person are made up here. Try your own.)

It reads the company's own website, a few pages at a time, and asks a small language model about the lines that speak of a
job. A second question to the same model doubts the first answer, and a third one looks for the usual mistakes before it says
"sure". A name counts only when it stands on the page, and for "sure" the job has to stand with it. Where the website leaves a doubt, it looks into official
company registers.

Python 3.10 or newer, no dependencies, MIT licence.

## How often it is right

When it says **sure**, it was right **123 times out of 125** in our last blind test: 98 of 100. Chance alone leaves the true share between
94 and 99.6. The judges were language models that opened the same websites, so a website that is out of date fools them as well. When it says **likely**, it was right
30 times out of the 40 we had judged, so look for yourself. Only the first name of an answer was judged, not who else is named, nor the LinkedIn address.

It says "sure" about few companies. Of 740 companies drawn by lot, three in ten had no website that could be read. Of the 520 others it was
sure about 125 (one in four), had a likely name for 75, and named nobody for 320.

The test was made with 0.1.0. 0.1.1 gives the same answer for 739 of the 740 companies: we ran it again over the saved pages and the saved
words of the model. For the last one it asks a question that 0.1.0 did not. This was the fifth test. The three before it missed the bar of 95, the last one by a single answer. The numbers of all five are in
[bench](https://github.com/Sumora/whorunsit/blob/main/bench/README.md), four of them company by company, without the names; also how the companies were drawn, and what to doubt.

**Why so often nobody?** Partly the companies: of 200 drawn by lot, 77 say it on no page and in no register that we could open. Partly this program: it does not find all who do.

## What it costs

About **0.03 cents a company** for the model (`gemini-3.5-flash-lite`, 27 cents for a thousand companies), and 6 seconds. Pages and registers cost
nothing. There is no service of ours in between and no account: your key, your computer.

## Install

```
pip install whorunsit
export GEMINI_API_KEY=...        # or OPENAI_API_KEY, or ANTHROPIC_API_KEY
whorunsit acme.com
```

**Another model.** Any service that speaks OpenAI's chat completions will do, also one on your own computer:

```
export WHORUNSIT_URL=http://localhost:11434/v1 WHORUNSIT_MODEL=qwen3
```

`WHORUNSIT_KEY` is its key if it wants one, `WHORUNSIT_PRICE=0.30/2.50` its price in dollars for a million tokens read and
written; without it no cents are counted, and `--max-cents` holds nothing back. A model on your own computer gets 300 seconds for an answer, any other 60;
`WHORUNSIT_SECONDS` says otherwise. The numbers above were made with `gemini/gemini-3.5-flash-lite`. How good other
models are at this, nobody has measured. You can: [bench](https://github.com/Sumora/whorunsit/blob/main/bench/README.md).

**No model at all.** Without a key, or with `--no-model`, fixed rules read the pages. They find a little
more than half as many people. They cannot tell how good an answer is, so all are "likely" unless an official register names them too. Of the 200 companies above they
named somebody for 57, and were right 51 times. Large groups are hard for them: of 23 well-known ones they named the right person for 8, and mostly nobody. Where a page
calls several people the chief, they name the first one and say so.

## Many companies

```
whorunsit --csv companies.csv --out answers.csv
```

The table needs a column `website`; `company` and `country` help when a website belongs to a group. Commas, semicolons or tabs will do, so what Excel saves
is fine. For every row that goes in one comes out, in the same order, and a company that stands there twice is asked once.

**Stop it and start it again** as you like: what is in `answers.csv` is not asked twice, except for websites that did not answer and rows for which the
model did not. A row that has reached `--max-cents` counts as answered. When the key is refused or the money is gone, the table stops and says so. When the service wants a pause, all rows wait. One file belongs to one run at a time.

**Norway takes its time:** its register wants ten seconds between two questions, and most companies need two. 200 Norwegian companies can take an hour; the
others go on meanwhile, and `--no-register` leaves it out.

## In Python

```python
from whorunsit import whorunsit

answer = whorunsit("acme.com", company="Acme Ltd")
if answer.level == "sure":
    print(answer.name, answer.job, answer.pages[0].url)
else:
    print(answer.but or answer.why)
```

## For AI assistants (MCP)

```json
{"mcpServers": {"whorunsit": {"command": "whorunsit", "args": ["--mcp"], "env": {"GEMINI_API_KEY": "..."}}}}
```

It has one tool, `who_runs_this_company`.

## What the three words mean

| | |
|---|---|
| **sure** | The page gives this person the top job, at this very company, today, and nothing on the dozen pages it reads speaks against it. Or an official register does. |
| **likely** | Somebody is named, but something is missing: a founder and no word on who leads now, the website of a whole group, an article without a date. The answer says what. |
| **nobody** | No page that it could read says it. That is the most frequent answer, and often the right one. |

## Where it fails

- **Three of four companies get no "sure" answer.** Many websites name nobody, or do not say who leads.
- **Websites that build their pages in the browser.** It reads what the server sends and runs no scripts.
- **Groups.** Several managing directors with equal titles, or a country's website under a foreign parent: the two wrong
  answers of the last test were one of several directors on a legal page, and a "Director" that was a rank and not the top job.
- **Old pages.** If a website still names the former chief and nothing on it says otherwise, so does this.
- **The neighbour's job.** Where a page has no boxes and a model is careless, somebody can get the job of the next person on the list. The program notices most of it, but not when the first name of the
  neighbour is on none of its lists.
- **Shops and restaurants** were hardly in the tests. Nobody knows how good it is there.
- **Text that nobody sees.** Many pages hold cards that open at a click, so hidden text is read like any other. A name that a website hides on purpose is read as well.
- **Behind a proxy.** Pages and the model are asked directly: `HTTP_PROXY` and `HTTPS_PROXY` are not looked at.

## Manners

- It asks `robots.txt` first and takes no for an answer. It says who it is: `whorunsit` in the user agent.
- Between two requests to one website lies half a second at least, or up to five if its robots.txt asks for that. It reads a dozen pages or so at most, for a minute at most.
- Where a website's certificate is broken, it reads the page without one, as it does for websites that have none.
- It does not open LinkedIn, Facebook and the like, or pages that want a login, and it uses no copy of the web made by others. Where the page that names
  somebody links their LinkedIn address itself, the answer passes it on (`profile`).
- Official registers are asked only where their terms allow it: Norway, France, Czechia, Slovakia and Latvia, and the United
  Kingdom with your own free key in `COMPANIES_HOUSE_KEY` (that one had no part in our tests). The sentence that allows it stands beside each one in
  [registers.py](https://github.com/Sumora/whorunsit/blob/main/src/whorunsit/registers.py).
- It finds no e-mail addresses and no telephone numbers, and it cannot be searched by a person's name.
- Whoever does not want to be named can say so, and no copy of the next release or a later one names them: [PRIVACY.md](https://github.com/Sumora/whorunsit/blob/main/PRIVACY.md).

If you write to the people it finds, the law of their country applies to you.

## Development

```
pip install -e . pytest ruff
pytest && ruff check .
```

---

Made by the people behind [Sumora](https://trysumora.com), which uses it to find whom to write to.
