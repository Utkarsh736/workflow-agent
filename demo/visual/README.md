# workflow-agent — visual walkthrough

A short, silent 16:9 explainer for the `workflow-agent` project, made with
[fframes](https://github.com/dmtrKovalenko/fframes). Editorial visual language:
warm paper, ink, one vermilion accent, a dotted grid, Instrument Serif for
display, DM Sans for body copy and Space Mono for code.

1920×1080 at 30 fps, about 45 seconds, no audio: it is meant to autoplay in a
README.

| scene | what it says |
| --- | --- |
| Hook | papers keep arriving; the digest remembers what you have seen |
| Digest | one command in, a real digest sheet out |
| Loop | the model picks tools; the loop executes them and feeds results back |
| Memory | process-local run state vs. persistent SQLite seen memory |
| Run | the command to run it, then the wordmark |

Real content from `digest/2026-10-06.md` is used in the digest and memory
scenes.

## Preview

```sh
cargo run --release -- preview
```

Space pauses, `h`/`l` step, `j`/`k` jump between scenes, `q` quits.

## Check a change

```sh
cargo run --release -- timeline          # scenes, duration, frame ranges
cargo run --release -- inspect           # missing fonts/media, clipped text, panics
cargo run --release -- frame 3s,50%,end  # PNGs plus problems found in them
cargo run --release -- strip Loop -n 12  # contact sheet of one scene
```

`inspect --pops` also reports one-frame pops, such as a cursor blink or a typed
character. Those are expected.

## Render

```sh
cargo run --release -- render            # writes out.mp4
```

## Build notes

The video is silent, so `fframes_native_player` is built without its `audio`
feature; that avoids needing ALSA headers.

Linux builds need the ffmpeg development libraries the fframes encoder links
against, including a compatible `libx264`. If the loader cannot find them, point
the build at them with `LIBRARY_PATH` and run the binary with `LD_LIBRARY_PATH`.
