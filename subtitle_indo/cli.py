"""subtitle-indo: automatic Indonesian subtitles, local and offline.

Turns a video or audio file into SRT subtitles, karaoke ASS subtitles
(word by word highlight, Shorts style), and optionally a burned-in MP4.

Transcription runs locally with faster-whisper (preferred) or
openai-whisper (fallback). No API key, no upload, works offline after
the model is downloaded once.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile


# ---------------------------------------------------------------- engines

class Word:
    __slots__ = ("start", "end", "text")

    def __init__(self, start, end, text):
        self.start = start
        self.end = end
        self.text = text.strip()


def transcribe_faster_whisper(path, model_name, language):
    from faster_whisper import WhisperModel

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(
        path,
        language=language,
        word_timestamps=True,
        vad_filter=True,
    )
    words = []
    for seg in segments:
        for w in seg.words or []:
            if w.word.strip():
                words.append(Word(w.start, w.end, w.word))
    return words


def transcribe_openai_whisper(path, model_name, language):
    import whisper

    model = whisper.load_model(model_name)
    result = model.transcribe(path, language=language, word_timestamps=True)
    words = []
    for seg in result.get("segments", []):
        for w in seg.get("words", []):
            if w["word"].strip():
                words.append(Word(w["start"], w["end"], w["word"]))
    return words


def transcribe(path, model_name, language):
    try:
        return transcribe_faster_whisper(path, model_name, language)
    except ImportError:
        pass
    try:
        return transcribe_openai_whisper(path, model_name, language)
    except ImportError:
        sys.exit(
            "No transcription engine found. Install one:\n"
            "  pip install faster-whisper   (recommended, faster on CPU)\n"
            "  pip install openai-whisper   (fallback)"
        )


# ---------------------------------------------------------------- captions

def segment_words(words, max_words=4, max_gap=0.8, max_duration=3.5):
    """Group words into short punchy caption lines.

    A new line starts when the line already has max_words words, when
    there is a pause longer than max_gap seconds, or when the line
    would run longer than max_duration seconds.
    """
    lines = []
    current = []
    for w in words:
        if current:
            gap = w.start - current[-1].end
            duration = w.end - current[0].start
            if len(current) >= max_words or gap > max_gap or duration > max_duration:
                lines.append(current)
                current = []
        current.append(w)
    if current:
        lines.append(current)
    return lines


def srt_time(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ass_time(seconds):
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_srt(lines, out_path):
    with open(out_path, "w", encoding="utf-8") as f:
        for i, line in enumerate(lines, 1):
            text = " ".join(w.text for w in line)
            f.write(f"{i}\n{srt_time(line[0].start)} --> {srt_time(line[-1].end)}\n{text}\n\n")


ASS_HEADER = """[Script Info]
Title: subtitle-indo karaoke
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Arial,{font_size},&H0000FFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def write_ass(lines, out_path, font_size=84):
    """Karaoke ASS: words start white, highlight yellow as they are spoken.

    In ASS karaoke, PrimaryColour is the sung colour and SecondaryColour
    is the unsung colour, so Primary is yellow and Secondary is white.
    """
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(ASS_HEADER.format(font_size=font_size))
        for line in lines:
            parts = []
            prev_end = line[0].start
            for w in line:
                # include the silence before the word in its karaoke span
                span_cs = max(1, int(round((w.end - prev_end) * 100)))
                parts.append(f"{{\\k{span_cs}}}{w.text}")
                prev_end = w.end
            text = " ".join(parts)
            f.write(
                f"Dialogue: 0,{ass_time(line[0].start)},{ass_time(line[-1].end)},"
                f"Karaoke,,0,0,0,,{text}\n"
            )


# ---------------------------------------------------------------- ffmpeg

def extract_audio(input_path, tmpdir):
    """Extract 16 kHz mono WAV for transcription. Returns input as-is
    when it is already a plain audio file whisper can read directly."""
    ext = os.path.splitext(input_path)[1].lower()
    if ext in (".wav", ".mp3", ".flac", ".ogg", ".m4a"):
        return input_path
    out = os.path.join(tmpdir, "audio.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", input_path,
         "-vn", "-ac", "1", "-ar", "16000", out],
        check=True,
    )
    return out


def burn_subtitles(input_path, ass_path, out_path):
    # ffmpeg ass filter needs the path escaped for the filter parser
    escaped = ass_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", input_path,
         "-vf", f"ass='{escaped}'",
         "-c:a", "copy", "-movflags", "+faststart", out_path],
        check=True,
    )


# ---------------------------------------------------------------- main

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="subtitle-indo",
        description="Automatic Indonesian subtitles, local and offline. "
                    "Outputs SRT plus karaoke ASS, optional burned-in MP4.",
    )
    parser.add_argument("input", help="video or audio file (mp4, mov, mp3, wav, ...)")
    parser.add_argument("--model", default="small",
                        help="whisper model: tiny, base, small (default), medium, large-v3")
    parser.add_argument("--language", default="id",
                        help="language code (default id; use auto to detect)")
    parser.add_argument("--max-words", type=int, default=4,
                        help="max words per caption line (default 4, Shorts pacing)")
    parser.add_argument("--font-size", type=int, default=84,
                        help="karaoke font size at 1080x1920 (default 84)")
    parser.add_argument("--srt-only", action="store_true",
                        help="only write the SRT file, skip ASS")
    parser.add_argument("--burn", action="store_true",
                        help="also burn karaoke subtitles into a new MP4")
    parser.add_argument("--out-dir", default=None,
                        help="output directory (default: next to the input file)")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.input):
        sys.exit(f"Input not found: {args.input}")
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg is required but not found in PATH.")

    language = None if args.language == "auto" else args.language
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.input))
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.input))[0]

    print(f"Transcribing {args.input} (model={args.model}, language={args.language}) ...")
    with tempfile.TemporaryDirectory() as tmpdir:
        audio = extract_audio(args.input, tmpdir)
        words = transcribe(audio, args.model, language)

    if not words:
        sys.exit("No speech detected.")
    lines = segment_words(words, max_words=args.max_words)
    print(f"Got {len(words)} words in {len(lines)} caption lines.")

    srt_path = os.path.join(out_dir, stem + ".srt")
    write_srt(lines, srt_path)
    print(f"Wrote {srt_path}")

    if not args.srt_only:
        ass_path = os.path.join(out_dir, stem + ".ass")
        write_ass(lines, ass_path, font_size=args.font_size)
        print(f"Wrote {ass_path}")
        if args.burn:
            burned = os.path.join(out_dir, stem + "-subtitled.mp4")
            burn_subtitles(args.input, ass_path, burned)
            print(f"Wrote {burned}")
    elif args.burn:
        sys.exit("--burn needs the ASS file; do not combine it with --srt-only.")


if __name__ == "__main__":
    main()
