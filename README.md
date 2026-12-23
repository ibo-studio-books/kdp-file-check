# kdp-file-check

An Agent Skill that checks your Amazon KDP paperback files **before** you upload them: page size, bleed, margins, spine
width, cover size, embedded fonts, picture resolution and the Kindle cover.

It runs on your own computer. Your book is not uploaded anywhere by the script, and the file is never changed.

## Example

A cover made for white paper, but the book is printed on cream:

```text
Cover cover.pdf: 6x9 in, 300 pages, cream paper
  PASS  file security: not locked
  PASS  page count: 300  (wanted: 24 to 776 for 6x9, cream)
  PASS  one page: 1  (wanted: back, spine and front in one single page)
  FAIL  cover size: 12.9256 x 9.2500 in; it fits white or standard-color paper  (wanted: 13.0000 x 9.2500 in, spine 0.7500 in)
```

## Install

```bash
pip install pypdf Pillow
# Poppler: apt install poppler-utils | brew install poppler
```

Copy this folder to `~/.claude/skills/kdp-file-check` and ask: *"Is my book ready for KDP?"*
The folder follows the open Agent Skills format (`SKILL.md`), so other agents that read it can use it too.

## Without an agent

```bash
python3 scripts/kdp_check.py size --trim 6x9 --paper cream --pages 300
python3 scripts/kdp_check.py interior book.pdf --trim 6x9 --paper cream
python3 scripts/kdp_check.py cover cover.pdf --trim 6x9 --paper cream --pages 300
```

`--json` gives the result as data. The exit code is 1 when something fails.

## What it does not do

- No hardcover and no EPUB check.
- It does not see text that is part of a picture, the barcode area or crop marks. The skill tells the agent to look.
- It cannot promise that KDP accepts a file. Use KDP's previewer and order a proof.

The numbers come from KDP's public help pages, with links and date in [references/kdp-rules.md](references/kdp-rules.md).

## Tests

```bash
pip install pytest reportlab && python3 -m pytest tests -q
```

## About

Made by **IBO Studio Books**, a small publisher of printable journals and activity books:
[Payhip](https://payhip.com/ibostudio) · [Ko-fi](https://ko-fi.com/ibostudiobooks/shop)

Written with the help of AI. MIT licence. Not connected with or endorsed by Amazon. Amazon, KDP and Kindle are trademarks
of Amazon.com, Inc. or its affiliates.
