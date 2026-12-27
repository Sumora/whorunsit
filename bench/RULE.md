# How the companies were drawn

This rule and `draw.py` were written down and fixed before the draw. (Afterwards only two things changed in `draw.py`: a part that dealt out questions for
another purpose is gone, and it can compare fingerprints of websites.) The seed is a number nobody could know at that
moment: the randomness of a round of the public beacon [drand](https://drand.love) that lay in the future.

| | |
|---|---|
| Seed | drand (default network) round **6763110**, due 26 December 2026, 22:32:00 UTC. `python3 -I draw.py seed 6763110` |
| List WORLD | "Free Company Dataset" of People Data Labs, CC BY 4.0, the copy of 28 July 2025 named in `draw.py` (SHA-256 `2d529f10…cfc2`): 32.3 million companies, half of them with website, country, trade and size |
| List EUROPE | TED, the tender gazette of the EU: every award notice from 1 September to 30 November 2026 that gives the winner's website and size. "European Commission reuse notice" (Decision 2011/833/EU) |

**Why two lists.** Every row of WORLD is a company with a page on LinkedIn. That flatters any tool that finds people
there. EUROPE holds ordinary firms that have won a public contract (builders, engineers, cleaners, suppliers); only two
in three of them stand in WORLD. Results for each list alone are in [README.md](README.md).

## Steps

1. Keep a row that has a name, a website, a country, a trade and a size. The website has to be a domain of the company's
   own: no page at LinkedIn, Facebook, Wix, Booking and the like, no address of a government, school or army. In EUROPE the
   notice has to name exactly one winner. 23 trades that are no companies are left out (government, schools, churches,
   charities, museums and so on; the list is in `draw.py`).
2. Size: small = up to 50 people, middle = 51 to 200 (EUROPE: 50 to 250), large = more.
3. WORLD has five groups of countries: US and Canada; UK, Ireland, Australia, New Zealand; EU and EFTA; Asia; everywhere
   else. Each gives 25 small, 15 middle and 10 large companies. EUROPE gives 60, 36 and 24. Together 370.
4. The order inside a cell is `sha256(seed | website)`, smallest first.
5. So that no trade and no country fills the test: at most 3 companies of one trade in one size (EUROPE 8); in the last three
   groups of WORLD at most 5, 3 and 2 small, middle and large companies of one country; in EUROPE at most 8 of one country.
6. **By hand, before any tool runs:** each website is opened once. A company is thrown out only for one of these reasons, the
   reason is written into `thrown_out.csv`, and the next row of its cell moves up:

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

   Whether the site names its boss is **not** a reason and is not looked at in this step. How many fell to each reason is part
   of the report: 243 dead, 60 refuse machines, 28 a brand or branch, 19 not theirs, 19 no company, 12 over, 2 one person. `refuses machines` matters most there: a tool that reads websites, like ours, would say nothing about these
   companies, while a tool with a database of its own might know them. So this test is kind to website readers by that number.
7. Later draws take the next rows of the same two queues, with the same quotas and caps, after everybody who was drawn or
   thrown out before: `draw.py pick queue_world.csv queue_europe.csv used.csv`. Step 6 falls away there: nobody looks at a
   website beforehand, and a website that turns out to belong to somebody else counts as wrong.

| draw | companies | used for |
|---|---|---|
| first | 370 | 150 of them are test 2; the rest was used for building or not at all |
| second and third | 740 | test 3 |
| fourth and fifth | 740 | test 4 |
| sixth and seventh | 740 | test 5 |

Test 1 had another draw (Norway's company register, OpenStreetMap, Wikidata, and companies that an earlier version of our
own search had found). Its companies are not listed here, its numbers are.

## What this draw is not

It is not a picture of the whole economy. Companies without a website are missing. Middle and large companies are drawn far
more often than they exist, on purpose. EUROPE holds firms that sell to the state and hardly a restaurant or a hairdresser.
Sizes are what the company (WORLD) or the buyer (EUROPE) typed in.
