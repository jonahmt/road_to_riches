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
