# How often is it right? Six blind tests

The six blind tests that we made for this program alone are on this page, the missed ones as well: tests 1 to 5 with a
model, test 6 without one. In two more it stood beside other tools, with a model
([whorunsit-benchmark](https://github.com/Sumora/whorunsit-benchmark)): on 28 December, 79 companies, 15 of the 16 people
it named were right; on 29 December, 30 companies, 10 of 13, and 6 of its 7 "sure" ones.

- Tests 1 to 5 all ran on 27 December 2026, test 6 after them. Each program was frozen first and asked once. No company
  was used twice.
- The rule of the test (who judges, and what counts as passed) was written before the draw in tests 1, 4, 5 and 6, and
  after it in test 2. In test 3 it was changed when the program had read the websites. Each time nobody had seen an
  answer.
- The bar for tests 1 to 5 was 95 of 100. From test 3 on, the lower end of the range must not be under 90 either. Test 6
  has no bar.
- In tests 1 and 2 the bar was laid on all answers, those of a paid search included. From test 3 on it was laid on the
  "sure" ones only.
- In tests 1 and 2 the readers wrote down who runs the company. From test 3 on they were shown a name, with wrong ones
  planted among them. From test 5 on they also had the saved pages of websites that had gone offline; in test 4 two such
  answers count as wrong.
- In tests 4 and 5 the program was told the website and the company's name, in test 6 only the website.
- Test 3 began with 370 companies. They gave only 51 "sure" answers, so 370 more were added before anybody had looked at
  one.

"Range" on this page is where the true share lies 95 times out of 100 (Wilson).

## Without any model

`--no-model`: no key, no cost. Fixed rules read the pages. Test 6 is about them alone.

670 companies were drawn with a new seed after the program had been frozen. The rule stands in [RULE.md](RULE.md). All
three versions answered over the same saved pages.

| version | could read | named somebody | right | wrong | nobody can tell | right of 100 | range |
|---|---|---|---|---|---|---|---|
| **0.1.2, as it was frozen** | 456 | 153 | **122** | 25 | 6 | **79.7** | 73 to 85 |
| 0.1.1 | 457 | 144 | 111 | 28 | 5 | 77.1 | 70 to 83 |
| 0.1.0 | 445 | 137 | 108 | 24 | 5 | 78.8 | 71 to 85 |

0.1.2 finds more: 13 right names that 0.1.1 did not have, and 2 the other way round. Whether it is also right more often
when it names somebody, this test cannot say: the ranges overlap almost whole.

By size, 0.1.2: 40 of 46 right at companies with up to 50 people, 51 of 65 at middle ones, 31 of 42 at large ones. Only 4
of the 153 answers were "sure", because a register said the same; all 4 were right.

The first name of every answer was judged by two readers. They agreed on 187 of 189 names. A third one read the 2 where
they differed and the 6 where both could not tell. "Nobody can tell" counts as not right. The readers called none of the 21
planted wrong names right.

**The program has changed since.** What it had got wrong was looked at only after these numbers had been written down. Of
the 670 first answers 10 are others in the released 0.1.2. None of the 122 right ones is lost, and 9 of the 25 wrong ones
are gone: 5 times it names nobody now, 4 times somebody else, whom nobody has judged. The tenth is a founder of whom
nobody could tell; there it names nobody now. So the released 0.1.2 names 147 people on these companies and not 153. That
is no result: whoever repairs what a test has shown does better on that test. The numbers that count are those of the
table.

**What went wrong.** Eight of the 25 run a mother, a sister or a daughter of the company, or the house where its website
is kept. Two websites belong to another company today. Three were invented people from website templates that nobody had
filled in. Three held a smaller post, such as one member of a board of eight. Two had been given the job of the person
next to them, and one was no person but a company. Two chair a board and do not run the house, two only answer for the
website, one was a guest on the front page, and one is a founder whom only the data for search engines knows.

**Older runs, which do not count.** On the 200 companies of `open200.csv` 0.1.0 named 56 people, 50 of them right, and an early 0.1.1 named
57, 51 of them right. The rewritten rules then named 55, 49 of them right, but their makers had seen the six mistakes of
the early run before. On 310 other companies the rules as they were before the last repairs named 66 people, 53 of them
right and one undecided, and 0.1.0 named 65, 52 of them right. The mistakes of all these runs were used to repair the
rules, so test 6 counts and these do not.

**Against a model.** Over the saved pages of tests 4 and 5 (1,480 companies) the rules of 0.1.2 name somebody for 300, and
0.1.2 with the model for 415 (the programs of the two tests themselves: 419). The 33 against 57 in the table "Others" below come from older rules. Companies that say it in
Japanese, Chinese or Korean are hardly among those whom the rules name.

## With a model

| test | companies | program | "sure" answers | right | of 100 | range | |
|---|---|---|---|---|---|---|---|
| 1 | 149 | the first one, with a paid search where the website is silent | 94 | 89 | 94.7 | 88 to 98 | missed, by one answer. The website alone: 60 of 63 |
| 2 | 150 | a mended one, in the same way | 40 | 35 | 87.5 | 74 to 95 | missed. The website alone (`test2.csv`): 28 of 33. For 28 companies the money for the search did not last |
| 3 | 740 | the same with "sure" and "likely" | 104 | 93 | 89.4 | 82 to 94 | missed |
| 4 | 740 | written anew: this package without its third question | 140 | 132 | 94.3 | 89 to 97 | missed, by one answer |
| **5** | 740 | with a third question that looks for the usual mistakes | 125 | **123** | **98.4** | 94 to 99.6 | **passed** |

In tests 1 and 2 there were no levels yet, so all answers stand in the column "sure". The paid search is not in this
package. After a missed test its companies became material for building, and the next test took new ones. Test 5 ran
with the last state before 0.1.0, which gives the same 740 answers. 0.1.2 gives the same first answer for 739 of them.

**What went wrong in test 4.** A dummy name in a website template that nobody had filled in. The chief of a whole group
on the website of one of its companies. Two former chiefs on old pages. The head of one branch. A name that only a
leftover page shows. Two more websites had gone offline before the readers came. Nobody could decide there, and that
counts as wrong.

**And in test 5.** One of several managing directors on a legal page, where somebody else heads the country. And
somebody whose "Director" is a rank and not the top job.

**What was not smooth in test 5.** Both readers of one half said yes to two of its planted names, and by our own rule
such readers are not used. We had planted badly: by the pages both do lead their companies. So two new readers read that
half again, with two other planted names, and their answers count. With the first readers it would have been at least
121 of 125, a pass as well.

One of the 123 belongs to a company whose website stands in the list under a namesake in another country. The person
does run the company of the website. One of the two readers called the website somebody else's, and by the rule only
both could make it wrong. Whoever counts it as wrong gets 122 of 125, 97.6 of 100 (93 to 99), a pass as well.

It went from 94.3 to 98.4, on other companies. That may be the third question, or chance (p = 0.11).

## How much it finds with a model

| test | could be read | sure | likely | nobody |
|---|---|---|---|---|
| 3 | 512 of 740 | 104 | 43 | 365 |
| 4 | 531 of 740 | 140 | 79 | 312 |
| 5 | 520 of 740 | 125 | 75 | 320 |

The companies come from two lists, see [RULE.md](RULE.md). Of WORLD, a list from July 2025 that nobody has cleaned, four
websites in ten could not be read in these tests; of EUROPE one in ten. They were gone, refused machines, or forbade it
in robots.txt.

Right "sure" answers by list: WORLD 37 of 41, 65 of 71 and 58 of 58 in tests 3, 4 and 5; EUROPE 56 of 63, 67 of 69 and
65 of 67.

In tests 4 and 5 "likely" was judged too, without a bar: 40 names each, taken in an order fixed before. In test 4 35 of
40 were right (87.5 of 100, range 74 to 95), in test 5 30 of 40 (75.0, range 60 to 86). In test 5 "likely" also holds
what the third question had taken out of "sure".

## Others, on the same companies

150 of the companies of test 4, judged by the same readers. They did not know that several programs were in the list.
Each program may name one person.

| | right | wrong or undecided | names nobody |
|---|---|---|---|
| whorunsit of test 4, sure and likely | 51 | 6 | 93 |
| whorunsit of test 4, only sure | 32 | 4 | 114 |
| whorunsit of test 4 without a model | 30 | 3 | 117 |
| one plain question to the same small model, with the three best pages that whorunsit had found | 41 | 4 | 105 |
| a larger model from memory, no pages (gemini-3.8-flash) | 14 | 60 | 76 |
| [companyscope-mcp](https://github.com/Stewyboy1990/companyscope-mcp), a scraper that also does other things (commit a3f1c09) | 1 | 0 | 149 |

The numbers are small: between the first four rows nothing is proven. What helps most is finding the right pages: a plain
question about them found 41 people where the program found 51, with about the same share of mistakes. What does not work
is asking a model what it remembers.

Commercial databases are not in the table. The terms of the two we looked at do not allow a published comparison.

## How many companies say it at all

`open200.csv`: 200 companies of the first draw whose websites open (383 others had been thrown out: 243 dead, 60 refuse
machines, 80 for other reasons). Here two readers looked, before any program had seen them, whether anybody says who
runs them.

They read the company's own website and official registers: the pages that a machine had shown them as likely, and up to
six more of their own choice. They agreed on 188, and a third look decided the rest. The readers were language models
here too.

**For 121 somebody is named (60 of 100, range 54 to 67). For 77 we found no public page that says it.** 2 websites were
unusable. 111 stand on the company's own website, 10 only in a register. By size there is no difference that 200 companies
could show: small ones 62 of 99, middle ones 34 of 61, large ones 25 of 40. If you find the answer for one of the 77,
please tell us.

## What to doubt

- The readers are language models (Claude), not people. They open the pages themselves and are checked with planted
  wrong names. In test 3 each accepted 1 of 30, in tests 4 and 5 none in the answers that count. Their instructions are
  in [READERS.md](READERS.md).
- We built the program and ran the tests. A language model of the same family as the judges (Claude) wrote most of the
  program, too.
- Which companies: see [RULE.md](RULE.md). Middle and large ones are drawn more often than they exist, and hardly any
  shop or restaurant is in it.

## The files

- `test2.csv` to `test5.csv` have one line for each company: website, country, list, size, whether the website could be
  read, the level of the answer, and right, wrong or undecided. An empty result means that nobody judged it.
- `test6.csv` has website, country, list, size, whether any version could read the website, and for each of the three
  versions right, wrong or "cannot tell". Empty means that it named nobody. 0.1.2 is there as it was frozen for the test.
- `open200.csv` has website, country, list and size, whether somebody says who runs the company, and where.
- `thrown_out.csv` has the 383 websites of the first draw that were thrown out, and why.

There is no column for a person's name. 95 websites (12 of them in `thrown_out.csv`) that we recognised as a person's
full name or business are given as `sha256:` and the first 16 signs of the hash. Test 1 is missing because part of its
companies came out of our own work.

**What you cannot check from these files:**

- whom the program named, and so whether any one "right" is right. We leave the names out for the sake of the people.
- what was "likely" in test 3: it stands together with "nobody".
- which list a company of test 2 came from, and whether its website could be read.
- what the rules named in the older runs. The 310 companies are in no file, and neither are the 60 well-known ones of the
  README.
- how many websites each of the three versions of test 6 could read: the table has one column for all three (457).
- the comparison with others, the costs and the times.
- when the rules of the tests were written. We did not publish them at the time, so you have only our word.

## Do it yourself

```
python3 draw.py                                              # explains how the companies were drawn
whorunsit --csv companies.csv --out answers.csv              # any table with a column "website"
python3 score.py shuffle answers.csv > questions.jsonl       # for two readers, people or models
python3 score.py count answers.csv R1.jsonl R2.jsonl
```
