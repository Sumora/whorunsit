# What has changed

## 0.1.1 (28 December 2026)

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
