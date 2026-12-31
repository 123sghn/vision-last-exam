# Revisiting one site in a fibre survey

One field is missing from an electron microscope survey of a polished glass-fibre composite. The technician wants to rescan just that field. **Which site is missing?** Give its grid column and row.

## Survey

- The microscope visited a complete square grid of nine columns and nine rows, once per site. The 80 surviving images are `/workspace/field01.png` through `/workspace/field80.png`, in shuffled order. The missing site is interior. The entire perimeter is present.
- The first column is on the left and the first row is at the top. Columns increase towards the right and rows increase downwards. The fields all have the same orientation. Allow for small common scan rotation and distortion.
- Horizontal and vertical stage pitch were each about 90 micrometres, within half a micrometre per step. Each grayscale image shows a central square of about 71.9 micrometres. Adjacent images have no overlap. A strip of material is absent between them even where no field is missing.
- The bright, approximately circular sections are real fibres. Neighbouring fibres can touch but have distinct interiors. Some fibres are cracked or chipped, and the matrix between fibres has polishing marks.

## Answer

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key `site`. Its value must be an array of two JSON integers [column, row], each from 2 to 8 inclusive. Use one-based numbering on the full grid. Only the exact site scores 1. All other answers score 0, including malformed JSON, duplicate keys, nonstandard constants and trailing text beyond whitespace. The file must be regular, without a byte order mark, and at most 4096 bytes.
