# What has changed

## 0.1.2 (29 December 2026)

**If you have 0.1.0 or 0.1.1, please update.** Without a key 0.1.1 names more wrong people than it should. It took a founder
who has been dead for more than eighty years out of the menu of a legal page. It showed employees whose title is "Product
Owner" as "Owner". It took a street for a part of somebody's name. From a register it could name an ordinary member of the
board, though the chair stands in the same list. And one hostile website can stop 0.1.0 for hours.

**Without a model**
- New: where no card and no legal page names anybody, it reads plain sentences, such as "our founder and CEO, Ann Lee" and
  "Acme was founded in 2019 by Ann Lee" (only with a year from 2010 on). Then also what a page tells search engines
  (schema.org), and the company's own news of the last 400 days. "Our founder, Ann Lee" without a year names nobody: she
  may have been dead for fifty years.
- New: where it finds founders only, the answer says so: "a founder, which does not say who runs it now". And where only the
  news names somebody: "only their news says so".
- New: it no longer reads the handbook of a product, and a page in a second language comes last. That leaves more of its
  twelve pages for those that matter.
- The sample crew of a website kit, which stands there until somebody writes their own, is nobody.
- A title goes much less often to the person on the next card where this one shows only a first name, or a name that it does
  not know. On pages without a box for each person it still can.
- Two people of one family with the same first letter are two. Of Karl and Klaus Brandt 0.1.1 saw one.
- Whoever stands under "Hébergeur" runs the house where the website is kept, and not the company.
- Whoever answers for the website and has a department ("Directeur de la publication : Paul Blanc, directeur de la
  communication") does not run the company.
- "Geschäftsführer: Karl Brandt – Prokurist: Tim Koch" no longer makes Tim Koch the managing director. In such a line it
  names nobody.
- Four chief executives on the front page are guests. And beside an executive director a "President" under the heading
  "Board of Directors" is not the answer.
- "Directievoorzitter" runs the company.
- "Pôle MOE" of "Directeur Pôle MOE" is a department and no person.
- "Product Owner", "Art Director", "Principal Engineer" and "Partner Manager" run no company.
- "Company founder Robert Lee" in a menu is a link, and does not say who runs the company today.
- Whoever stands under "Subsidiaries", or under a heading such as "Globex GmbH", runs that company and not this one.
- "Co-founder & CTO @ Segment" has founded Segment and not this company.
- A customer whose praise stands on the page, or an investor, is less often taken for the chief.
- On a legal page the title in "Ann Lee, Managing Director" is hers, and not that of the person in the next line.
- Names and jobs as headings of two sizes, or names in one row and jobs in the next: each job stays with its person.
- Under a heading such as "Our team" the owner comes before somebody who only founded the company.
- "Inhaberin: Ann Lee Rosenweg 12" is Ann Lee. The street is no part of her name.
- People called Sá, Sas or Sia are no longer taken for a company, and "CEO: Guoqing Zhang" is read.
- "Chairman of the Board of Management" runs the company.
- "Chief Executive Officer | LinkedIn" does too. The last word is that of a link.
- "Harvard Business School" or "Software Engineer" below "CEO" no longer hides the chief.
- The Turkish imprint (künye) is read.
- A French "Directeur de la publication" is shown with the whole title.

How often the three versions are right without a key, on 670 companies (five of them had been in other tests of ours two
hours before, see RULE.md): "Without any model" in
[bench](https://github.com/Sumora/whorunsit/blob/main/bench/README.md). Of 153 people that 0.1.2 named as it was frozen for the test, 122 were right.

**With a model**
- We ran 0.1.2 over the saved pages and the saved answers of the model from the fifth blind test. For 739 of the 740
  companies the first answer is that of 0.1.0: the same person and the same word for how sure it is, or nobody.
- New, with a model and without: a website template that nobody has filled in names nobody. An auditor in the French
  register runs no company. Where no manager stands in a register, the chair of the board is named and no other member.
- A long card that has the name at its foot no longer ends in an error.
- When it finds nobody it says: "Nobody was found on the pages that were read." Before, it said that no page says who runs
  the company, and it cannot know that.

**Documents.** What was untrue in the documents of 0.1.1, or was not said:
- "Our last blind test": by now there are newer ones, beside other tools, with a model. On 29 December 10 of the 13 people
  it named were right, and 6 of its 7 "sure" ones.
- "Sure ... nothing on the dozen pages it reads speaks against it": it is the model that is asked for objections. If two
  people share the top job, an answer that the model made sure mostly does not mention the other.
- Whoever has asked to be left out: the list goes by website, and copies that are installed learn of it only when they are
  updated. That was not said.
- "Where a website's certificate is broken, it reads the page without one": it tries the address without https, and where
  that leads back to https it cannot read the website.
- "Small companies say it most often": by size there is no difference that 200 companies could show.
- That names in Hindi or Thai letters are hardly ever found, and that a key sends lines of the pages to Google, OpenAI or
  Anthropic, was not said in the README.
- "The three before it missed the bar of 95": four of the five tests missed it.
- "The rule of every test was written down before its companies were drawn": that of test 2 was written after the draw, and
  that of test 3 was changed after it. Nobody had seen an answer yet.
- "The bar has not moved since": in tests 1 and 2 it was laid on all answers, since test 3 on the "sure" ones only.
- All five tests ran on one day, 27 December 2026. That was not said.
- In tests 4 and 5 the program also got the company's name. That was not said.
- "Sumora, which uses it to find whom to write to": Sumora's product does not use it yet.
- "The one who had written it" was not our CEO. A language model (Claude) wrote most of the code, the tests and these pages.
- "Takes no for an answer": it obeys robots.txt. When a website refuses one page, it still asks for others.
- The 200 companies "drawn by lot" are those whose websites open. 383 others had been thrown out before.
- Without a model it finds "a little more than half as many people": it is about 70 where a model finds 100.
- "Why this is allowed": we think that it is, and no lawyer has checked it.

## 0.1.1 (28 December 2026)

*Some sentences in this part were wrong. See 0.1.2 above.*

We let a language model loose on 0.1.0, with the order to break it, and it broke in 40 places. The repaired one went to three more in turn, who found 29, 21 and 19, most of them in the repairs.
What follows are the ones you may notice. There will be a next one: please open an issue when you meet it. **If you have 0.1.0, please update:** one hostile website could stop it for hours or fill the memory of your computer, and with a careless model it
could be "sure" of something that no page says.

Judged again over the saved pages and answers of the last blind test, 0.1.1 gives the same answer for 739 of the 740 companies. For the last one it has a question more: its managing
director has an apostrophe in her name, and 0.1.0 could not see her. And because repairs can cost right answers, we also ran both with a stand-in for the model that always gives the right name:
of 698 companies whose chief we knew, 0.1.0 is sure of 384 and 0.1.1 of 382.

**Who is named, and how surely**
- With a model, nobody could be called O'Brien, O'Neill or D'Angelo.
- From "Ann Cole, CEO" and "Bo Lee, CFO" a careless model could make an Ann Lee. Now a name has to stand on the page in one piece (or as in "Ann and Bo Lee"), and to its end: "Juan Carlos" is Juan Carlos López.
- A name and a job are shown in the letters of the page, not in those of the model.
- "Vice President" is no president, and "Assistant to the CEO" no CEO, whatever the model says. "President, North America", "CEO of Globex" and "Product Owner" are no more than "likely", and the answer shows
  the whole title.
- When the page gives the job to somebody else, on the next card, in the same line or in the same sentence, the answer is no more than "likely". It has to see that this is a person for that: a neighbour
  whose first name is on no list can still be missed.
- In a family firm Peter Lee is not Paul Lee: not in the register, and not when the model warns that somebody stands above.
- The only number on a website may be that of the web agency or of the host. Without `--company` the name in the register has to fit the website, or stand in its own footer.
- acme.com that leads to the website of another company: at most "likely", and the answer says where it leads.
- "She was a partner here from 2011 to 2015" does not mean that the chief has left, nor do the years at her university. "Ann Lee was CEO until 2019, and Bo Ray is CEO now" does.
- Without a model: where two people are called the chief, the third in rank is not the answer. 0.1.0 got several of the largest companies wrong that way. Whoever stands below the card of the owners is
  not an owner, "Numéro de TVA" and "Zarząd Przedsiębiorstwa" are nobody, a president under "Board of Directors" is mostly one of another company, and "CEO", with "Builds the software" below it, is no chief of another company any more: that is how 0.1.0
  overlooked the one who had written it.
- New: `profile`, the person's LinkedIn address, where the company's own page links it for this very person. It is passed on and never opened. The table has no column for it.

**Hostile and broken websites**
- A robots.txt, a site map or a page that is built to hurt no longer stops the program. A website gets a minute in all.
- More websites open: with a broken certificate, with a door that wants to know the protocol, with a front page in English that is not there.
- A robots.txt that leads somewhere else is followed only to another robots.txt.

**Tables**
- For every row one row comes out, in the same order. Two companies with one website are two questions, one company typed in three ways is one.
- When the key is refused, the money is gone or the service wants a pause, the table stops or waits, and says so. Before, the rules answered for the rest, without a word.
- Semicolons, tabs and what Excel saves are read. Ctrl-C ends within two seconds and keeps what is done. A last line that was cut off is mended.
- Norwegian companies wait for their register without holding up the others.
- Two rows that only their country tells apart keep their own answers. `--out` may be a link.

**Models of your own**
- 300 seconds for a model on your own computer, `WHORUNSIT_SECONDS` for any other number.
- `localhost:11434/v1` is taken as http, what stands behind a `?` in the address is kept, and newer models that want other words for the limit get them.
- An answer that cannot be read is spoken of. One that comes as an item of a list can be read.

**Assistants (MCP)**
- The server ends when its client goes, cancelled calls stop, a ping is answered at once, and a letter that is none does no harm.

**Privacy**
- The words that are shown as a proof are the line with the name and the one with the job. What stands around them is left out: on a legal page that was often where somebody lives. A line that goes on
  to an address, a number or a private life is cut there, as far as the program knows the words for it.
- Whoever asked not to be named is taken out of an answer that names somebody else as well: out of the words, the job, the page address and the company's name.
- No e-mail address and no telephone number in the company's name either, nor in seven more spellings.
- The key for the British register stays with the British register.
- PRIVACY.md names everything that is sent.
- 16 more websites in the tables of the tests turned out to be people's full names. They stand there as fingerprints now, and PRIVACY.md no longer says that we find them all.

**Tests**
- New: `bench/open200.csv`, 200 companies, and for how many of them anybody can find out who runs them; and how often the rules alone find it.

## 0.1.0 (27 December 2026)

The first one.
