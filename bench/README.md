# How often is it right? Five blind tests

The rule of every test was written down before its companies were drawn. The program was frozen first, asked once, and nobody
looked at a name before the readers had answered. No company was used twice. After a missed test the companies became
material for building, and the next test took new ones. **Every blind test of this program is in this table, the missed ones as well.**

The bar has been 95 of 100 from the start. Before the third test we added that the lower end of the range must not be under 90. The bar has not
moved since. The measuring has, once: from test 5 on the readers also get the saved pages of websites that have gone offline before they came; in test 4 two such answers count as wrong. Test 3 was meant to have 370 companies; they gave only 51 "sure" answers, so 370 more were added before anybody had looked at an
answer. Tests 4 and 5 had 740 from the start.

| test | companies | program | "sure" answers | right | of 100 | range | |
|---|---|---|---|---|---|---|---|
| 1 | 149 | the first one, all its answers | 63 | 60 | 95.2 | 87 to 98 | the website alone; no levels yet |
| 2 | 150 | a mended one, all its answers | 33 | 28 | 84.8 | 69 to 93 | missed |
| 3 | 740 | the same with "sure" and "likely" | 104 | 93 | 89.4 | 82 to 94 | missed |
| 4 | 740 | written anew: this package without its third question | 140 | 132 | 94.3 | 89 to 97 | missed, by one answer |
| **5** | 740 | with a third question that looks for the usual mistakes | 125 | **123** | **98.4** | 94 to 99.6 | **passed** |

"Range" is where the true share lies 95 times of 100 (Wilson). Tests 1 and 2 also measured an older program of ours that goes on
with a paid web search where the website is silent: 89 right and 5 wrong in test 1, 35 and 5 in test 2. That search is not in this package.

**What went wrong in test 4:** a dummy name in an unfilled website template; the chief of a whole group on the website of one of its companies;
two former chiefs on old pages; the head of one branch; a name that only a leftover page shows. Two more websites had gone offline before the readers came, so nobody
could decide, and that counts as wrong.

**And in test 5:** one of several managing directors on a legal page, where somebody else heads the country; somebody whose "Director" is a rank and
not the top job.

**What was not smooth in test 5.** Both readers of one half said yes to two of its planted names, and by our own rule such readers are not
used. We had planted badly: by the pages both do lead their companies. So two new readers read that half again, with
two other planted names, and their answers count. With the first readers it would have been at least 121 of 125, a pass as well.
One of the 123 belongs to a company whose website stands in the list under a namesake in another country; the person does run the company of the
website. One of the two readers called the website somebody else's, and by the rule only both could make it wrong. Whoever counts it as wrong gets 122 of 125, 97.6 of 100 (93 to 99), a pass as well.

That it went from 94.3 to 98.4 because of the third question is likely, and not proven (p = 0.11).

## How much it finds

| test | could be read | sure | likely | nobody |
|---|---|---|---|---|
| 3 | 512 of 740 | 104 | 43 | 365 |
| 4 | 531 of 740 | 140 | 79 | 312 |
| 5 | 520 of 740 | 125 | 75 | 320 |

Three websites in ten could not be read at all: gone, refusing machines, or forbidding it in robots.txt. The list of companies is from
2025 and nobody has cleaned it.

Right "sure" answers by list: WORLD 37 of 41, 65 of 71 and 58 of 58 in tests 3, 4 and 5; EUROPE 56 of 63, 67 of 69 and 65 of 67.

"Likely" was judged too, without a bar, 40 of them in each test, taken in an order fixed before: 35 of 40 right in test 4 (87.5, range 74 to 95), 30 of 40 in test 5 (75.0, range 60 to 86). In test 5 it also holds
what the third question had taken out of "sure".

## Others, on the same companies

150 of the companies of test 4, the same readers, who did not know that several programs were in the list. Each may name one person.

| | right | wrong or undecided | names nobody |
|---|---|---|---|
| whorunsit of test 4, sure and likely | 51 | 6 | 93 |
| whorunsit of test 4, only sure | 32 | 4 | 114 |
| whorunsit of test 4 without a model | 30 | 3 | 117 |
| one plain question to the same small model, with the three best pages that whorunsit had found | 41 | 4 | 105 |
| a larger model from memory, no pages (gemini-3.8-flash) | 14 | 60 | 76 |
| [companyscope-mcp](https://github.com/Stewyboy1990/companyscope-mcp), a scraper that also does other things (commit a3f1c09) | 1 | 0 | 149 |

The numbers are small: between the first four rows nothing is proven. What helps most is finding the
right pages; a plain question about them is as good on these 150. What does not work is asking a model what it remembers.

Commercial databases are not in the table. The terms of the two we looked at do not allow a published comparison.

## How many companies say it at all

`open200.csv`: 200 companies out of the first draw, asked the other way round. Before any program had seen them, two readers looked for whoever runs each one, on the company's own website and in official registers, up to
six pages of their own choice after a machine had shown them the likely ones; they agreed on 188, and a third look decided the rest. **For 121 somebody is named (60 of 100, range 54 to 67), for 77 we found no public page that
says it**, 2 websites were unusable. 111 stand on the company's own website, 10 only in a register. Small companies say it most often (62 of 99), middle and large ones less (59 of 101). The readers were language
models here too. If you find the answer for one of the 77, please tell us.

**whorunsit 0.1.1 without any model** (`--no-model`, no key, no cost) named somebody for 57 of the 200: 51 right, 6 wrong, 89 of 100 (range 79 to 95). Whoever was not among the readers' answers was looked up by two more, who did not
know where a name came from and had right and planted wrong ones among them; they caught all five planted ones. One of the six wrong ones was a label of a legal page ("Numéro de TVA") taken for a name; that is repaired since, and we count it all the same. The same with a model has not
been run on these companies yet.

## What to doubt

- The readers are language models (Claude), not people. They open the pages themselves and are checked with planted wrong
  names, of which they accepted none in test 4 and none in test 5 in the answers that count (in test 3 each accepted 1 of 30). Their instructions are in [READERS.md](READERS.md).
- We built the program and ran the tests.
- Which companies: see [RULE.md](RULE.md). Middle and large ones are drawn more often than they exist, hardly any shop or restaurant is in it.

## The files

`test2.csv` to `test5.csv` have one line for each company: website, country, list, size, whether the website could be read, the level of the answer, and
right, wrong or undecided. An empty result means that nobody judged it. There is no column for a person's name, and 57 websites (12 of them in `thrown_out.csv`) that we recognised as a
person's full name or business are given as `sha256:` and the first 16 signs of the hash. Test 1 is missing because part of its companies came out of our own work.

**What you cannot check from these files:** whom the program named, and so whether any one "right" is right: we leave the names out for the sake of the people. Also what was "likely" in test 3 (it stands together with "nobody"), which list a company of test 2 came from and whether it could
be read, the comparison with others, costs and times. And that the rules were written before the draws: they were, but we did not
publish them at the time, so you have only our word and the time of the seed.

## Do it yourself

```
python3 draw.py                                              # explains how the companies were drawn
whorunsit --csv companies.csv --out answers.csv              # any table with a column "website"
python3 score.py shuffle answers.csv > questions.jsonl       # for two readers, people or models
python3 score.py count answers.csv R1.jsonl R2.jsonl
```
