# Pennants in the Sun

[Listen to the recording](Pennants.m4a) or open the [multitrack MIDI](Pennants.mid)
in a sequencer. The MIDI uses General MIDI approximations for the plucked strings
and percussion. Its tempo is 100 quarter notes per minute, which gives the 6/8
melody a pulse of 66⅔ dotted quarters per minute.

The [game recording](../../../web/public/trodain/pennants.flac) starts with
four bars of introduction. Bars 5–60 are the theme. Bars 61–64 replay bars 5–8
with the previous phrase still ringing. Web Audio plays through bar 64, then
returns to bar 9. Keep the 100 ms of audio beyond the loop end for resampling.
See [court playback](../../../design/web_client.md) for the timing.

## Rendering the score

The game only loads the FLAC. The optional offline renderer uses Python 3.11
with NumPy 1.26, available in Blender 4.5 on this workstation. It reads the
GarageBand orchestral and upright bass libraries and the Prince Hall One
impulse response installed on macOS. Those libraries stay on the workstation.
MIDI export only requires Python 3.11.

Run from the repository root in a shell with Python 3.11 on the path.
The output goes into a scratch directory for auditioning before replacement.

```sh
src="$PWD/artifacts/trodain/music/source"
mkdir -p .runtime/pennants
cd .runtime/pennants
python3.11 "$src/score.py"
afconvert -f WAVE -d LEI16 "/Library/Audio/Impulse Responses/Apple/02 Medium Spaces/01 Rooms/02.0s Prince Hall One-OST.SDIR" room.wav
python3.11 "$src/mix.py"
afconvert -f flac -d flac game.wav pennants.flac
afconvert -f m4af -d aac -b 224000 audition.wav Pennants.m4a
```

## Pocket Change

[Three passes](Pocket-Change-preview.wav) · [Loop](Pocket-Change.wav) · [Editable score](Pocket-Change.mid)

This standalone stock-screen audition is a four-bar swing phrase in B flat
at 112 BPM. The stereo loop runs for 378,000 frames at 44.1 kHz. Play it
from frame zero to the end, then return to zero. The room reflections and
instrument tails wrap back to the first beat. Only the preview fades out.

The brass, saxophone and bass use local GarageBand instruments through the
same sampler as the courtyard score. The trumpet and trombone blend the
recorded attack with tuned harmonics that follow the instrument's tone over
time. The piano and drum kit are synthesized.
To render all three files from the repository root with Python 3.11 and NumPy
1.26 on the production Mac, run the following commands.

```sh
music="$PWD/artifacts/trodain/music"
mkdir -p .runtime/stock-preview
cd .runtime/stock-preview
PYTHONPATH="$music/source" python3.11 "$music/stock/render.py"
```

## Ticker Tape

[Two passes](Ticker-Tape-preview.wav) · [Loop](Ticker-Tape.wav) · [Editable score](Ticker-Tape.mid)

This separate stock-screen audition runs for eight bars at 96 BPM. The
marimba and electric piano trade phrases over fingerstyle bass, cross-stick
and hand drums. The WAV loops from the end back to the first frame every
20 seconds. The listening copy fades during its last two seconds.

The renderer synthesizes the keys, marimba and percussion and uses the
local GarageBand Fingerstyle Electric Bass library for the pluck. With
the same Python and NumPy setup as the courtyard score, run from the
repository root.

```sh
music="$PWD/artifacts/trodain/music"
mkdir -p .runtime/ticker-preview
cd .runtime/ticker-preview
PYTHONPATH="$music/source:$music/stock" python3.11 "$music/ticker/render.py"
```
