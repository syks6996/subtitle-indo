# subtitle-indo

Automatic Indonesian subtitles for your videos, fully local and offline.
One command turns a video into an SRT file, a karaoke ASS file with
word by word highlighting in Shorts style, and optionally a new MP4
with the subtitles burned in.

No API key. No upload. Your video never leaves your computer.
Transcription runs on CPU with [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
(Whisper `small` model by default, Indonesian language).

## Why

Indonesian creators burn karaoke captions into almost every Short,
Reel, and TikTok, because most people watch on mute. Doing it by hand
is slow, and online tools want a subscription or your footage.
subtitle-indo does it locally, free, in about the time the video takes
to play.

## Install

Requirements: Python 3.9+, [ffmpeg](https://ffmpeg.org/download.html) in PATH.

```bash
git clone https://github.com/syks6996/subtitle-indo.git
cd subtitle-indo
pip install -r requirements.txt
```

The first run downloads the Whisper model once (small is about 500 MB).
After that everything works offline.

Prefer the original engine? `pip install openai-whisper` also works,
subtitle-indo falls back to it automatically. faster-whisper is
recommended because it is several times faster on CPU.

## Usage

```bash
# SRT + karaoke ASS next to the video
python -m subtitle_indo video.mp4

# also burn karaoke subtitles into video-subtitled.mp4
python -m subtitle_indo video.mp4 --burn

# audio files work too
python -m subtitle_indo podcast.mp3

# faster, lighter model for drafts
python -m subtitle_indo video.mp4 --model base

# best accuracy, slower
python -m subtitle_indo video.mp4 --model large-v3

# longer caption lines for landscape video
python -m subtitle_indo video.mp4 --max-words 8 --font-size 64

# only the SRT
python -m subtitle_indo video.mp4 --srt-only
```

After `pip install .` the same commands work as `subtitle-indo video.mp4`.

| Flag | Default | Meaning |
| --- | --- | --- |
| `--model` | `small` | Whisper model size |
| `--language` | `id` | Language code, or `auto` to detect |
| `--max-words` | `4` | Max words per caption line (Shorts pacing) |
| `--font-size` | `84` | Karaoke font size at 1080x1920 |
| `--burn` | off | Burn ASS into a new MP4 with ffmpeg |
| `--srt-only` | off | Skip the ASS file |
| `--out-dir` | input folder | Where outputs go |

## Output

`video.srt` is a plain subtitle file for YouTube, editors, and players.

`video.ass` is karaoke style: big bold white words in the bottom third
that turn yellow exactly as they are spoken, using ASS `\k` tags per
word. Open it in VLC or burn it with `--burn`. See
[examples/contoh.srt](examples/contoh.srt) and
[examples/contoh.ass](examples/contoh.ass) for real output from an
Indonesian kids video.

Caption lines are short and punchy by design: a new line starts after
4 words, after a pause, or after 3.5 seconds, whichever comes first.

## Which model?

| Model | Download | Speed on CPU | Indonesian accuracy |
| --- | --- | --- | --- |
| `tiny` | 75 MB | very fast | rough, drafts only |
| `base` | 150 MB | fast | okay for clear speech |
| `small` | 500 MB | moderate | good default |
| `medium` | 1.5 GB | slow | better names and slang |
| `large-v3` | 3 GB | slowest | best available |

## Tips for Indonesian accuracy

- Keep `--language id`. Auto detection sometimes guesses Malay or
  English on short clips.
- Background music hurts. If your mix is loud, transcribe the clean
  voice track instead and burn onto the final video.
- Names and slang are the usual misses. `medium` or `large-v3` helps
  a lot there.
- The SRT is plain text. A 30 second fix pass in any editor beats
  re-rendering with a bigger model.

## Bahasa Indonesia

subtitle-indo membuat subtitle Bahasa Indonesia otomatis dari video
atau audio, sepenuhnya lokal dan offline. Satu perintah menghasilkan
file SRT, file ASS karaoke dengan highlight kata per kata gaya Shorts,
dan MP4 baru dengan subtitle menempel kalau pakai flag `--burn`.

Cara pakai:

```bash
pip install -r requirements.txt
python -m subtitle_indo video.mp4 --burn
```

Model `small` jadi default karena seimbang antara kecepatan dan
akurasi. Buat hasil terbaik pakai `--model large-v3`, buat draf cepat
pakai `--model base`. Video tidak pernah diunggah ke mana pun, semua
proses jalan di komputer sendiri. Cocok buat kreator Shorts, Reels,
TikTok, guru, dan podcaster.

## Roadmap

- [ ] Batch mode for a whole folder
- [ ] Style presets (karaoke, minimal, boxed)
- [ ] Custom dictionary for names and slang
- [ ] Speaker labels for podcasts
- [ ] Windows one-click installer

## Contributing

Issues and pull requests welcome. If a transcript goes wrong on your
video, an issue with the audio characteristics (music level, dialect,
model used) helps more than the video itself.

## License

MIT. See [LICENSE](LICENSE).
