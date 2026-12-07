# Render farm on Runpod

## Principle

Frames are independent, so the cost is total GPU-seconds times the price, almost regardless of how
many pods run. More pods only buy wall-clock time (plus about 15 minutes of setup each). Pick the GPU
with the best frames per dollar that is in stock, then take as many as you can get.

## Prices and speed

Live prices: `python scripts/farm/farm.py gpus` (reads `runpodctl gpu list`). On-demand prices read
from runpod.io/pricing and `runpodctl gpu list` on 2026-12-07, per hour:

| GPU id (`--gpu`) | Secure | Community | s/frame, 4K, 96 samples |
| --- | --- | --- | --- |
| `NVIDIA GeForce RTX 4090` | $0.89 | $0.34 | 6-11, measured |
| `NVIDIA GeForce RTX 5090` | $1.39 | $0.69 | 5-8, estimated (never in stock during the runs) |
| `NVIDIA L40S` | $1.09 | $0.79 | about 12, measured |
| `NVIDIA RTX 6000 Ada Generation` | $1.09 | $0.74 | about 12, estimated |
| `NVIDIA RTX A5000` | $0.27 | $0.16 | about 25, measured |
| `NVIDIA GeForce RTX 3090` | $0.50 | $0.22 | about 22, estimated |

Prices move and stock is thin (often "Low"); trust `farm.py gpus` over this table. Seconds per frame
vary with the shot: a wide with the whole room costs about twice a macro.

Community cloud is cheaper, but a public SSH port is not guaranteed there (runpodctl's own help says
so), and in the measured runs every community request with `--ports 22/tcp` came back with no
capacity. Plan on secure cloud.

## Measured runs (November 2026)

| Film | Frames | Pods | Wall clock | Runpod cost |
| --- | --- | --- | --- | --- |
| Claude builds the logo | 1,152 | up to 7 (4x RTX 4090, 2x L40S, 1x A5000) | 67 min | $5.31 |
| Founder at the desk | 1,008 | 3x RTX 4090 (913 frames) + a local RTX 4060 (95 frames) | 63 min | $3.02 |

So "about $3-5 of GPU per film" was true in November 2026 at those prices. Film one includes about
$1 of waste: two pods that never became reachable, idle time while debugging uploads, and L40S pods
taken for speed. `farm.py estimate` reproduces both figures within about 15 %.

## The spending cap

`farm.py create` refuses to run without `--max-usd`. It estimates the render (frames x seconds per
frame x live price, plus setup per pod, times 1.3), stops if that is above the cap, and rents nothing
without `--yes`. The cap is stored in `renders/farm_state.json`; `status` prints spend so far against
it (rate x hours since each pod was created) and warns above 80 %. Ask the user for the cap before
phase 8, and tell them the burn rate whenever the pod count changes.

Read the account balance before and after with `farm.py balance` (`runpodctl user`). Runpod's GraphQL
API is deprecated and due to retire in early 2027, so the scripts do not use it.

## Procedure (`scripts/farm/farm.py`)

1. `create --count N --gpu ID --max-usd X --yes`: rents N pods of one GPU type and stops at the first
   refusal (no capacity). Run it again for a second type, or a few minutes later; stock comes back.
2. `start --samples 96`: packages `blend/film.blend`, `scripts`, `ui`, the traced logo and fonts
   (60-360 MB), uploads to every pod, runs `pod_setup.sh` (Blender tarball, FFmpeg, one small GPU
   test frame that must exist before any range is started), splits the frames in proportion to GPU
   speed and starts `pod_render.sh` in the background.
3. `status`: frames finished per pod, and spend against the cap.
4. `fetch`: when a pod's Blender has exited and every frame of its range exists, `pod_encode.sh` packs
   the range into a 10-bit 4:4:4 mezzanine; it is downloaded and accepted only if the SHA-256
   matches and `ffprobe` counts the right number of frames. When every range is verified it writes
   `renders/mezz/concat.txt` and joins them into `renders/mezz/cg_full.mkv`.
5. `remove --yes`: deletes only pods whose range was verified locally (`--force` deletes the rest
   too, losing their frames). Then check the console for network volumes, which bill while they
   exist, and read the balance.

Every step takes `--dry-run`. The mezzanine exists because 1,000 16-bit 4K PNGs are about 26 GB.
Frames stay on the pod as the resumable source of truth until the mezzanine is verified.

## runpodctl 3.x notes (checked against v3.1, Dec 2026)

- Commands are noun-verb: `pod create | get | list | delete`, `gpu list`, `ssh add-key | list-keys |
  info`, `user`. The 1.x verbs (`create pod`, `remove pod`) are deprecated aliases.
- Output is JSON by default. `pod get <id>` carries an `ssh` block; `farm.py` reads the host and port
  from it, falls back to `ssh info <id>`, and treats "no public port 22" as not ready.
- GPU ids are long names such as `NVIDIA GeForce RTX 4090`. Take them from `gpu list`; some examples
  in the docs use other spellings.

## When things go wrong

- **Pod never reachable, "ssh not ready" for more than 6 minutes.** A bad draw. Delete it and create
  another; do not wait.
- **Upload truncates or crawls on one host.** Relay pod to pod: re-tar the project on a healthy pod,
  copy a throwaway SSH key to the slow pod, `scp` from the healthy pod's public address, delete the
  key. Verify the byte count; it often fails once. If commands to the pod also hang, drop the pod.
- **A pod finishes early.** Give it the tail of the slowest range: restart the slow pod with a
  narrower range (`pod_render.sh A B samples` skips finished frames), start the fast pod on the tail,
  and edit `renders/farm_state.json` to match so `fetch` packs the right ranges.
- **Mixed sample counts.** Keep one sample count within a shot; change only on a cut.
- **No capacity at all.** The local GPU is a legitimate worker: render the tail locally with
  `04_render.py --start A --end B`, encode it with the same FFmpeg settings as `pod_encode.sh`, and add
  it to `concat.txt` in frame order.
- **A local render at 1080p** of this kind of scene takes 2-5 s per frame on an RTX 4060 (96 samples,
  adaptive, OIDN): a 30-second film is about half an hour and needs no farm.

## Joining by hand

```
ffmpeg -f concat -safe 0 -i renders/mezz/concat.txt -c copy renders/mezz/cg_full.mkv
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 renders/mezz/cg_full.mkv
```
The frame count must equal `film.CG_END`. `concat.txt` lists `file 'cg_0000_0403.mkv'` lines in
frame order.
