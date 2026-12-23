---
name: kdp-file-check
description: Checks the files of an Amazon KDP paperback before upload - print interior PDF, full wraparound cover PDF and Kindle cover image. Use when someone asks whether a book file is ready for KDP, why KDP rejected a file, how wide the spine or cover must be, or wants page size, bleed, margins, fonts or image resolution measured. It measures and explains; it never uploads and never edits the file.
license: MIT
---

# KDP file check

Measure the real file with `scripts/kdp_check.py`, then explain each problem in one plain sentence with its fix. Never
guess a value that the script did not measure.

## What you need first

Ask only for what is missing: the file, the trim size in inches (for example 6x9), the paper and ink (`white`, `cream`,
`groundwood`, `standard-color`, `premium-color`), and whether pictures or colour run to the page edge (bleed). For a
cover also the final page count of the interior. The paper decides the spine, so do not assume it.

## Run it

```bash
python3 scripts/kdp_check.py interior book.pdf  --trim 6x9 --paper cream            # add --bleed when the book has bleed
python3 scripts/kdp_check.py cover    cover.pdf --trim 6x9 --paper cream --pages 200
python3 scripts/kdp_check.py kindle   cover.jpg
python3 scripts/kdp_check.py size     --trim 6x9 --paper cream --pages 200          # sizes only, no file needed
```

Needs `pypdf`; Poppler and Pillow add checks. A missing tool gives SKIP: say that this point was not checked. Hardcover
and EPUB files are outside this skill.

## Read the result

| Status | Meaning | What you say |
|---|---|---|
| FAIL | breaks a rule KDP publishes, or our limit for a clear miss | the fix, before upload |
| WARN | allowed or unclear, a person must look | what to look at and where |
| SKIP | not measured | that it is unknown, never «fine» |
| PASS | measured and right | one short line for all of them |

Check in this order, because each fault changes the next one:

1. **Page size and bleed** of the interior. If one page bleeds, the whole file is set up with bleed.
2. **Page count.** A late edit changes it.
3. **Margins.** The inside margin grows with the page count.
4. **Cover size**, last. A new page count or another paper makes the old cover wrong. When the width is off, the script
   names the paper or page count that the file would fit.

## Look yourself

The script reads live text and placed pictures. Open the cover and a few pages as images and check what it cannot see:
text inside pictures, the free place for the barcode on the back, crop marks, leftover template text, and whether the
title and author match the book details.

## Answer

Start with one line: ready, or not ready and why. Then the problems, each with measured, wanted and fix. Say what was
not checked. Do not promise that KDP will accept the file: only KDP's own previewer and a printed proof show that.

The numbers and their sources stand in `references/kdp-rules.md`. KDP changes its rules; when a user reports another
number, open the source page and trust KDP.
