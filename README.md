# whorunsit

Who runs this company? Give it a website. If it finds out there who runs the company, it names the person, says how sure
it is, and shows the page and the words that say it.

```
$ whorunsit acme-pumps.example --no-model
Ann Lee, Founder & CEO
  https://acme-pumps.example/about: "Ann Lee / Founder & CEO"
  likely (found by rules alone). 0 cents, 1.8 seconds.
```

(Company and person are invented.) It reads up to a dozen pages of the company's own website: with fixed rules, or with
a small language model, if you have a key for one from Google, OpenAI or Anthropic. A name counts only when it stands on
the page. Where the website leaves a doubt, it asks official registers. Python 3.10 or newer, no dependencies, MIT
licence.

## How often it is right

**Without a key.** Our blind test gave it 670 websites, drawn by lot, and nothing else. It could read 456 of them. It
named 153 people, and 122 of them were right: 80 of 100. Chance alone leaves the true share between 73 and 85. So one
name in five was wrong, or nobody could tell. Afterwards we repaired what the test had shown.

**With a key.** When it says **sure**, it was right **123 times out of 125** in the fifth of our own blind tests; chance
alone leaves the true share between 94 and 99.6 of 100. When it says **likely**: 30 times out of 40, so look for
yourself. It could read 520 of 740 websites. It was sure about 125 companies, had a likely name for 75, and named nobody
for 320. Two days later, in a small test beside other tools with 30 companies, 6 of its 7 "sure" names were right, and 10
of all 13.

Our five tests with a model all ran on one day, 27 December 2026, and the four before the fifth missed our bar of 95 in
100, the first and the fourth by a single answer. In the fourth and the fifth the program was also told the company's name
(`--company`). The fifth ran shortly before 0.1.0; 0.1.2 gives the same first answer for 739 of the 740.

**Who judged?** Language models (Claude) that opened the same websites, so a website that is out of date fools them as
well. They judged only the first name of an answer, not those behind "or" (we have seen many wrong ones) and not the
LinkedIn address. More in [bench](https://github.com/Sumora/whorunsit/blob/main/bench/README.md).

**Why so often nobody?** For 77 of 200 companies, drawn by lot, whose websites open, we found no public page that says
who runs them. The rest is the program: it does not find all who do. Of 60 well-known companies 15 could not be read.
Without a key it named somebody for 25 of the other 45. We had repaired it on some of these very websites, and nobody has
judged the 25.

## Install and run

```
pip install whorunsit
whorunsit basecamp.com --no-model
```

This needs no key and no account, and costs nothing. The rules find about 70 people where a model finds 100. They cannot
tell how good an answer is, so they say "likely", unless an official register names the person too. Where a page calls
several people the chief, they name the first one and say so.

```
export GEMINI_API_KEY=...        # or OPENAI_API_KEY, or ANTHROPIC_API_KEY
whorunsit basecamp.com
```

With a key a small model reads the lines that speak of a job. Those lines, what stands beside them (that can be an e-mail
address or a telephone number) and the first lines of the front page go to the service that gave you the key. Two more
questions look for mistakes before it says "sure". With `gemini-3.5-flash-lite`, the one model we have measured, that costs
0.02 to 0.04 cents a company on average (0.07 where it finds somebody) and takes 6 to 10 seconds. A key that is set in your shell is used, unless you say `--no-model`. For other models, also one on your own
computer, see `whorunsit --help`.

## What the three words mean

- **sure**: the page gives this person the top job, at this very company, today, and the model, asked twice more, saw
  nothing that speaks against it. Or an official register names this person. If others hold the same job, an answer that
  the model made sure mostly does not say so; one that a register made sure names them.
- **likely**: somebody is named, but something is missing, such as a word on who leads now. The answer says what.
- **nobody**: on the pages it read it found nobody with the top job, or it could not read the website. The answer says
  which. That is the most frequent answer, and often the right one.

## Where it fails

- **Websites that build their pages in the browser.** It reads what the server sends and runs no scripts.
- **Groups.** Several managing directors with equal titles, or a country's website under a foreign parent. One of the
  two wrong answers of the fifth test was one of several such directors. The other was a "Director" that is a rank.
- **Old pages.** If a website still names the former chief and nothing on it says otherwise, so does this.
- **Plain text.** A careless model can give somebody the job of the next person on the list. The program notices most of
  it, but not when it does not know the neighbour's first name.
- **First names alone.** Where a page gives only the first name of its chief, the title can go to the neighbour.
- **Unusual first names.** Without a key it goes by a list of first names. Whoever has another one is mostly found only
  under a heading such as "Our team". A model finds them.
- **Some languages.** Names in Hindi, Bengali, Tamil or Thai letters are hardly ever found, with a model too, and a Thai
  name can lose its last sign. Without a key Japanese, Chinese and Korean ones are hardly found either. Websites in
  languages whose words for a chief it does not know, such as Georgian, Albanian or Persian, mostly end with "nobody".
- **Customers and investors.** Where no heading says who they are, the rules can take one of them for the chief.
- **Shops and restaurants** were hardly in the tests. Nobody knows how good it is there.
- **Hidden text** is read like any other. **Proxies** (`HTTP_PROXY`, `HTTPS_PROXY`) are not used.

## Many companies

    whorunsit --csv companies.csv --out answers.csv

The table needs a column `website`; `company` and `country` help. For every row one comes out, in the same order. Stop
it and start it again as you like: what is in `answers.csv` is not asked twice, unless the website or the model did not
answer. When the key is refused or the money is gone, it stops and says so. Norway's register is slow: 200 companies can
take an hour, and `--no-register` leaves it out.

## In Python, and for AI assistants (MCP)

```python
from whorunsit import whorunsit
answer = whorunsit("basecamp.com")      # model=None: without a key
print(answer.level, answer.name, answer.job, answer.but or answer.why)
```

For an assistant, with one tool, `who_runs_this_company`:

    {"mcpServers": {"whorunsit": {"command": "whorunsit", "args": ["--mcp"], "env": {"GEMINI_API_KEY": "..."}}}}

## Manners and privacy

- It obeys `robots.txt` and says who it is. It waits half a second between two requests, or as long as that file asks
  for; where that is over five seconds, it waits five and reads three pages. If a website's certificate is broken, it
  tries the address without https. Where that leads back to https, it cannot read the website.
- It opens no LinkedIn, no Facebook and no page behind a login. Where the company's own page links a person's LinkedIn
  address, the answer passes it on. It finds no e-mail addresses and no telephone numbers.
- Registers are asked only where their terms allow it: Norway, France, Czechia, Slovakia, Latvia, and the United Kingdom
  with your own free key in `COMPANIES_HOUSE_KEY` (that one had no part in our tests).
- Nobody can be searched by name. Whoever does not want to be named can say so. From the next release on the program
  leaves them out for that company's website; copies that are installed already learn it when they are updated:
  [PRIVACY.md](https://github.com/Sumora/whorunsit/blob/main/PRIVACY.md).
- If you write to the people it finds, the law of their country applies to you.

## Others

By the same people: [people-api](https://github.com/Sumora/people-api) also searches the web; whorunsit reads only the
company's own website and official registers. In the newest blind
[test beside other tools](https://github.com/Sumora/whorunsit-benchmark) (29 December, 30 companies) whorunsit with a model named 13 people,
10 of them right, and people-api named 25, 23 of them right. The day before, on 79 companies: 16 (15 right) and 64 (49
right).

Made by the people behind [Sumora](https://trysumora.com), paid software for outreach on LinkedIn and Instagram. A
language model (Claude) wrote most of the code, the tests and these pages.
