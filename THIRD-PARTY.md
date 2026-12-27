# Work of others in this package

Everything here is written for this package, with two exceptions: the list of first names in the program, and the websites, countries and sizes in
the tables of the tests.

## First names

The list in `src/whorunsit/first_names.txt` is only used to tell
somebody's name from other words with capitals. It holds single first names, no person's whole name, and was put together from

- the name files of the **US Census of 1990**, which are in the public domain,
- the name lists of **[Faker](https://github.com/joke2k/faker) 40.83**, under the MIT licence below, and
- some hundred common first names added by hand.

## The licence of Faker

Copyright (c) 2012 Daniele Faraglia

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## The companies of the tests

Only in the folder `bench`, not in what `pip` installs. The tables `test2.csv` to `test5.csv` hold website, country and size of companies from

- the **[Free Company Dataset](https://docs.peopledatalabs.com/docs/free-company-dataset)** of People Data Labs, under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We drew some rows, put the sizes into three groups and left the other columns out.
- **[TED](https://ted.europa.eu)**, Tenders Electronic Daily, the tender gazette of the European Union. © European Union; reuse is allowed when the
  source is named (Commission Decision 2011/833/EU).
