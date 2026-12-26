# twinfiles

Find duplicate photos, videos and documents by content, whatever they are called. One Python file, no dependencies. It only reports and never deletes.

*Kompyuterdagi bir xil fayllarni topadi. Hech narsani oʻchirmaydi, faqat koʻrsatadi.*

## Usage

Requires Python 3.10 or newer.

```sh
python twinfiles.py ~/Pictures
python twinfiles.py ~/Pictures /media/backup --min-size 1000000
python twinfiles.py ~/Downloads --json > duplicates.json
```

Example output:

```
3 copies, 4.2 MB each
  Pictures/IMG_2041.jpg
  Pictures/IMG_2041 (1).jpg
  Pictures/old/trip.jpg

1 group(s) of duplicates, 8.4 MB could be freed
```

Files are compared by size first, then by the SHA-256 of their first 64 KB, and only then in full, so most large files are never read completely. Hard links and symbolic links are not counted as duplicates.

## Known limits

- Only exact copies match. A resized or re-encoded photo is a different file.
- Empty files are skipped unless you pass `--min-size 0`.

## License

MIT
