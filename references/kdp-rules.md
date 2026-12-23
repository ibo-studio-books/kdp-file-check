# KDP numbers used by the script

Read on 23 December 2026 from the KDP help pages below. Amazon can change them at any time. This project is not
connected with Amazon.

| Source | Page |
|---|---|
| A | Set Trim Size, Bleed, and Margins: https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6 |
| B | Create a Paperback Cover: https://kdp.amazon.com/en_US/help/topic/G201953020 |
| C | Paperback Submission Guidelines: https://kdp.amazon.com/en_US/help/topic/G201857950 |
| D | eBook cover image: https://kdp.amazon.com/en_US/help/topic/G200645690 |

## Interior

| Rule | Value | Source |
|---|---|---|
| Bleed | 0.125 in added to the width, 0.25 in to the height | A, C |
| Inside margin | 24-150 pages 0.375 in; 151-300 0.5; 301-500 0.625; 501-700 0.75; 701-828 0.875 | A, C |
| Outside, top, bottom | 0.25 in without bleed, 0.375 in with bleed | A, C |
| Pictures | 300 ppi or more at printed size | C |
| Fonts | all embedded, 7 pt or larger (the size is not measured by the script) | C |
| Page count | from 24 (standard colour from 72); the maximum depends on trim and paper, full table in the script | A |

## Cover

| Rule | Value | Source |
|---|---|---|
| Width | bleed + back + spine + front + bleed | B |
| Height | bleed + trim height + bleed | B |
| Spine per page | white 0.002252 in, cream 0.0025, standard colour 0.002252, premium colour 0.002347 | B |
| Spine per page, groundwood | 0.00235 in | C |
| Spine text | 0.0625 in clear of each fold | B, C |
| Front and back text | 0.125 in inside the trim line | B |

Example: 6 x 9 in, 300 pages, cream. Spine 0.75 in, cover 13 x 9.25 in.

**The pages disagree:** B allows spine text from 79 pages, C says «over 79 pages» and Cover Creator needs 80. The script
fails spine text under 79 pages. To be safe, use it from 80.

## Kindle cover

Ideal 1600 x 2560 px (width x height), at least 625 x 1000, at most 10000 a side, under 50 MB, RGB (D).

## Our own limits, not KDP's

- A page or cover may be 0.01 in off (rounding).
- A cover up to 0.0625 in off is a WARN, more is a FAIL.
- Spine text 0.04 to 0.0625 in from the fold is a WARN, because the box of a font is larger than its ink.
- More than 2 blank pages in a row, or many in total, is a WARN. KDP names no number.
