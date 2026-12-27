# People: what this does with names, and how to be left out

This tool answers one question: who runs this company? The answer is a person at work.
This page says what that means for that person, in the words of the law and in plain ones.

## To be left out

Write to **hi@trysumora.com** with the name and the company. You need not say why or prove who you are.

- **In the published test** there is no name of a person in any column, and websites that are a person's full name are replaced by a
  fingerprint. If you want your company's row out as well, say so.
- **In the tool itself:** every copy carries a list of people it never names, and yours is in it from the next release. The
  list holds no names: only a fingerprint of name and company. It does not show the name; but somebody who has a company in mind
  and tries many names could find out whether one of them is on it.
- **At the source:** the tool names only whom a company's own website or an official register names. If your
  company takes your name off its site, the tool does not find it there either. A company can keep the tool away altogether
  with two lines in its robots.txt: `User-agent: whorunsit` and `Disallow: /`.

## What is looked up, shown and kept

| | the tool on your computer | the published test |
|---|---|---|
| looked up | the company's own public pages, and official company registers | the same |
| sent on | with your own model key, to the service you chose: the lines of those pages that speak of a job **and what stands right beside them, which can be an e-mail address or a telephone number**, the first lines of the front page, and the addresses of the pages. To the registers: the company's name or number | to the readers, language models: website, company, country and the name |
| shown | name, job, the pages that say so | the company's website, and whether the answer was right; **no name** |
| kept | nothing, unless you ask for it: `--out` your table, `--cache` whole pages as they are for a week; older ones are deleted when it is used the next time | while the test is public |
| never looked for or shown | e-mail addresses, phone numbers, private addresses, pictures, birth dates, a search by a person's name, a list of everything one person does | the same |

## Why this is allowed (GDPR)

**Legal ground:** legitimate interest, Article 6 (1) (f). The three questions the law asks:

1. *Is there an interest?* Whoever has something to say to a company has a fair interest in saying it to the person who decides,
   and not to twenty others. The test serves everybody who wants to know how reliable such tools are.
2. *Is it needed?* A name and a job are the least that answers the question. Everything beyond is left out. For the test not
   even the name is needed, so it is not published.
3. *Does the person's own interest weigh more?* The data comes from the company's own website or an official register, where
   the person stands in a public role. Whoever is named there as managing director expects to be written to about the business. It says
   nothing about private life. What would tip the scale is left out: private contact data, search by person, profiles of
   a person's life.

**Not looked for, ever:** health, religion, politics, union membership, origin, family, money troubles. **Left out:** in the
registers of Norway and France the sole traders, and in France every company that has objected to being canvassed.

**Your rights:** to know what is kept about you, to have it corrected or deleted, and to object (Article 21). An objection is
always honoured, without weighing it against ours. You can also complain to your data protection authority.

**Who is responsible:** for the test, Sumora (hi@trysumora.com). For what you do with the tool on your own computer,
you are. If you keep the names it finds or write to these people, the same law asks the same of you: tell them where you have
the name from, stop when they say no, and check whether your country allows a first message at all.
