# Diagnosing audio you cannot hear

Measure by comparison inside the same file. All commands use ffmpeg only. `-hide_banner` keeps output short; `volumedetect` prints to stderr, so do not hide stderr.

## Reference ranking
1. The clean original, if it exists: measure both, subtract, the difference is the defect.
2. The pauses: whatever is audible in a gap was added (hum, rumble, hiss, room tone). Pauses cannot reveal filtering when the gaps sit at the quantization floor. A shelf applied to a clean take leaves the pause unchanged (for example -91 dB at both 1 kHz and 5 kHz) while the speech tilt moves by 5 dB.
3. The speech's own tilt across a few 1/3-octave bands (1k, 3.2k, 5k, 7k): a candidate, not a verdict.
4. The track against its own median over time (levels).

Never compare against a published average spectrum or a synthesized voice: two speakers differ by more than most defects.

## Band energy in proportional bands
Use proportional bandwidth; fixed-width bands manufacture high-frequency excess. One third of an octave is `f * 0.2316`.
```bash
third() {
  w=$(python3 -c "print(round($2*0.2316))")
  ffmpeg -hide_banner -i "$1" -af "bandpass=f=$2:width_type=h:w=$w,volumedetect" -f null - 2>&1 | grep -m1 mean_volume
}
third voice.wav 200; third voice.wav 1000; third voice.wav 3200
```
A low band more than about 4 dB above the 1 kHz band is a boom or mud candidate (indicative, one speaker).

## Noise floor
```bash
ffmpeg -hide_banner -i voice.wav -af astats=metadata=1 -f null - 2>&1 | grep -i 'noise floor'
```
`-inf` means digital silence in the gaps: no additive noise. A real number is whatever sits under the voice; cut a pause with `-ss`/`-t` and run the band recipe on that slice.

## Level over time
```bash
ffmpeg -hide_banner -i voice.wav -af ebur128=framelog=quiet -f null - 2>&1 | tail -6
for s in 0 1.2 2.4 3.6 4.8 6.0; do
  ffmpeg -hide_banner -ss $s -t 1.2 -i voice.wav -af volumedetect -f null - 2>&1 | grep -m1 mean_volume
done
```
LRA under about 3 LU is even. A 4 to 6 dB spread across windows is normal speech.

## Pitch before blaming the low end
A voice has no energy below its fundamental, so a missing 100 Hz on a 210 Hz speaker is the speaker. A boost near the fundamental is indistinguishable from a naturally chesty voice: measure it against the same file's midrange and report it as a candidate.

## Before applying a fix
State what you would expect to measure if you are wrong, and check that too.
