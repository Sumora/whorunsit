# How the companies were drawn

This rule of the draw and `draw.py` were written down and fixed before the draw. (Afterwards only two things changed in `draw.py`: a
part that dealt out questions for another purpose is gone, and it can compare fingerprints of websites.) The seed is a
number nobody could know at that moment: the randomness of a round of the public beacon [drand](https://drand.love) that
lay in the future. Test 6 has a seed and a rule of its own, at the end of this page.

| | |
|---|---|
| Seed of tests 2 to 5 | drand (default network) round **6763110**, due 26 December 2026, 22:32:00 UTC. `python3 -I draw.py seed 6763110` |
| List WORLD | "Free Company Dataset" of People Data Labs, CC BY 4.0, the copy of 28 July 2025 named in `draw.py` (SHA-256 `2d529f10…cfc2`): 32.3 million companies, half of them with website, country, trade and size |
| List EUROPE | TED, the tender gazette of the EU: every award notice from 1 September to 30 November 2026 that gives the winner's website and size. "European Commission reuse notice" (Decision 2011/833/EU) |

**Why two lists.** Every row of WORLD is a company with a page on LinkedIn. That flatters any tool that finds people
there. EUROPE holds ordinary firms that have won a public contract (builders, engineers, cleaners, suppliers); only two
in three of them stand in WORLD. Results for each list alone are in [README.md](README.md).

## Steps

1. Keep a row that has a name, a website, a country, a trade and a size. The website has to be a domain of the company's
   own: no page at LinkedIn, Facebook, Wix, Booking and the like, no address of a government, school or army. In EUROPE
   the notice has to name exactly one winner. 23 trades that are no companies are left out (government, schools,
   churches, charities, museums and so on; the list is in `draw.py`).
2. Size: small = up to 50 people, middle = 51 to 200 (EUROPE: 50 to 250), large = more.
3. WORLD has five groups of countries: US and Canada; UK, Ireland, Australia, New Zealand; EU and EFTA; Asia; everywhere
   else. Each gives 25 small, 15 middle and 10 large companies. EUROPE gives 60, 36 and 24. Together 370.
4. The order inside a cell is `sha256(seed | website)`, smallest first.
5. So that no trade and no country fills the test: at most 3 companies of one trade in one size (EUROPE 8); in the last
   three groups of WORLD at most 5, 3 and 2 small, middle and large companies of one country; in EUROPE at most 8 of one
   country.
6. **Before any tool runs** a script opens each front page and a language model reads it. No person did. A company is
   thrown out only for one of these reasons, the reason is written into `thrown_out.csv`, and the next row of its cell
   moves up:

   | reason | meaning |
   |---|---|
   | `dead` | no website there, an error, an empty page, "coming soon", a domain for sale, on two tries at least ten minutes apart |
   | `not theirs` | the address now belongs to somebody else, or is only a page on another site |
   | `no company` | a public body, a school, a charity, a church, a club, a person's private page |
   | `a brand or branch` | the site is one of a larger company's and says so: who runs it is another question |
   | `over` | closed, insolvent, or bought and merged into another company, says the site |
   | `one person` | a one-person business named after that person: the answer stands in the question, and it is a private person's name |
   | `refuses machines` | the site's robots.txt forbids reading it, or it shows a check for humans instead of a page: our readers cannot make a key there |
   | `twice` | the same company was drawn already |

   Whether the site names its boss is **not** a reason and is not looked at in this step. How many fell to each reason
   is part of the report: 243 dead, 60 refuse machines, 28 a brand or branch, 19 not theirs, 19 no company, 12 over, 2
   one person. `refuses machines` matters most there: a tool that reads websites, like ours, would say nothing about
   these companies, while a tool with a database of its own might know them. So this test is kind to website readers by
   that number.
7. Later draws take the next rows of the same two queues, with the same quotas and caps, after everybody who was drawn
   or thrown out before: `draw.py pick queue_world.csv queue_europe.csv used.csv`. The seed was public by then. So
   anybody could work out which companies come next, but nobody could choose them. Step 6 falls away there: nobody looks
   at a website beforehand, and a website that both readers call somebody else's counts as wrong.

| draw | companies | used for |
|---|---|---|
| first | 370 | 150 of them are test 2, 200 are `open200.csv`; 20 were examples |
| second and third | 740 | test 3 |
| fourth and fifth | 740 | test 4 |
| sixth and seventh | 740 | test 5 |
| two more, with a new seed | 670 | test 6 |

Test 1 had another draw (Norway's company register, OpenStreetMap, Wikidata, and companies that an earlier version of
our own search had found). Its companies are not listed here, its numbers are.

## What this draw is not

It is not a picture of the whole economy. Companies without a website are missing. Middle and large companies are drawn
far more often than they exist, on purpose. EUROPE holds firms that sell to the state and hardly a restaurant or a
hairdresser. Sizes are what the company (WORLD) or the buyer (EUROPE) typed in.

## Test 6: what a stranger gets without a key

This rule was written on 28 December 2026, 23:40 UTC: before the program was frozen, before the seed existed and before
anybody knew a company.

1. **What is asked.** `whorunsit WEBSITE --no-model`: the website's address and nothing else, no key, and official
   registers as the program asks them by itself. The program is frozen, and its commit is written down, before the seed
   exists. The two public versions before it, 0.1.0 and 0.1.1, answer over the same saved pages and the same saved
   answers of the registers.
2. **Which companies.** `draw.py` with a new seed: a round of drand that lies at least five minutes in the future when
   it is named. Twice 370 companies, the second time with the first 370 taken out. Every website that any test or any
   building work of ours has used is taken out before (more than 4,400). Nobody opens a website before the program does.
   Websites that are dead or refuse machines stay in and count as "could not be read".
3. **What is judged.** The first name of every answer of the three versions, each person of a company once. Planted
   wrong names are mixed in, one for about eight real ones: somebody else from the same websites who holds another job
   there. Two readers (language models) decide by [READERS.md](READERS.md), each alone: yes, no, or cannot tell. They
   are not told that a program was asked, nor that names are planted. Where they differ a third one decides.
4. **What is published, whatever it is.** For each version: companies asked, websites that could be read, named
   somebody, right, wrong, cannot tell; and the share of right ones among all that it named, with its 95 % range
   (Wilson). "Cannot tell" counts as not right. The same by size of company. And how many planted names were called
   right.
5. **One run.** A company is asked again only after a technical fault of ours (the machine, its network), and the text
   says so. What the readers find is not repaired before the numbers are written down. If the rules are changed
   afterwards and before the release, the text says how many of the first answers differ.

**What came of it.** The program was frozen on 29 December 2026 at 01:04:55 UTC. The seed was drand round 6769188, due at
01:11:00 UTC. EUROPE has hardly any small company left that no test has used, so both draws together gave 670 companies
and not 740. They are from 82 countries. (The table gives the countries of EUROPE as codes and those of WORLD as names.)
Each of the three versions was asked once. Five companies had slipped through step 2: they had been in our comparisons with
other tools in the two hours before. hevo.nl had been asked with whorunsit itself, and all three versions were wrong there;
perco.be, okppip.pl, vilniauskarjerai.lt and drakehourigan.com only with other tools.
