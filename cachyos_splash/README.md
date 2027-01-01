# cachyos_splash

A boot splash, login screen and lock screen for CachyOS: the CachyOS "C" built
from layers of dark frosted glass, floating in a void. Its glow dials up from nothing to a
smoulder. The lit cells are the blue facets of the original logo. It comes in six colours.

![The glow dialling up, in every colour](images/colours.gif)

The same picture sits behind the login and lock screens, with a matching colour scheme and font:

![The lock screen](images/lock-screen.png)

![The lit logo](images/logo-1024.png)

![The glow sequence](images/sequence-strip.png)

## Colours

![The six colours](images/colours.png)

Pick one with `--colour NAME` on any install command; the default is `orange`.
`./setup.sh --colours` lists them.

| Name | Glow | Fade |
|---|---|---|
| `orange` | ember orange | all panels together |
| `blue` | blue | all panels together |
| `teal` | teal | all panels together |
| `violet` | violet | all panels together |
| `orange-blue` | orange at the lower left through pink to blue at the top | panel by panel, in a jumbled order |
| `teal-blue` | teal and blue in patches, the original logo's colours | panel by panel, in a jumbled order |

With `blue`, `teal`, `violet` and `teal-blue`, the login screen's accent colour and the boot
splash's message text follow the glow. `orange-blue` keeps the orange accent.

## What needs KDE

Only the login and lock screen parts. The rest works on any desktop.

| Part | Needs |
|---|---|
| The frames, logos, GIFs and video in `images/` | nothing: they are plain PNG, GIF and MP4 files |
| Boot splash | Plymouth with the `script` plugin; any distribution, any desktop |
| Login screen | KDE Plasma 6 with Plasma Login Manager |
| Lock screen | KDE Plasma 6 |
| `render/ember.py` | Blender |

On another desktop, install the boot splash with `sudo ./setup.sh --boot` and use a frame from
`images/<colour>/full/` (the last one, `ember-039.png`, is fully lit) or the logo as your lock or
login background with your own tools.

## What it sets up

| Where | What | Command |
|---|---|---|
| Boot splash | Plymouth theme `ember`: fades up on boot, down on shutdown | `sudo ./setup.sh` |
| Login screen | wallpaper plugin `cachy.ember` for Plasma Login Manager, the `Ember` colour scheme and the Chakra Petch font | `sudo ./setup.sh` |
| Lock screen | the same wallpaper plugin, for your user | `./setup.sh --lock` |

Other options:

- `--colour NAME`: add to any of the install commands, for example `./setup.sh --lock --colour violet`.
- `sudo ./setup.sh --boot`: boot splash only; nothing KDE is touched.
- `sudo ./setup.sh --login`: login screen only, without rebuilding the initramfs.
- `sudo ./setup.sh --test`: show the installed splash for 8 seconds (run it from a text console).
- `./setup.sh --revert`: put back the lock screen; with `sudo`, the boot splash and login screen too.

The script backs up what it replaces in `~/.local/state/ember/` and `/var/backups/ember/`.

## Requirements

- Boot splash: Plymouth with the `script` plugin, and `plymouth` in your initramfs hooks.
  The script rebuilds the initramfs with `limine-mkinitcpio` or `mkinitcpio`; on other systems
  it tells you to rebuild it yourself.
- Login and lock screens: KDE Plasma 6 (`kwriteconfig6`). The login screen part is for Plasma
  Login Manager, not SDDM.

Made and tested on one CachyOS laptop. The login screen settings rely on Plasma Login Manager's
config keys as of Plasma 6.8; "Apply Plasma Settings" in System Settings > Login Screen
overwrites the colours and font.

## Contents

- `setup.sh`: the installer.
- `plymouth/ember/`: the Plymouth theme.
- `wallpaper/cachy.ember/`: the Plasma wallpaper plugin (KDE only). It plays once each time it appears, then holds.
- `colors/Ember.colors`: a KDE colour scheme, near-black with an ember orange accent (derived from Breeze Dark).
- `fonts/`: Chakra Petch, under the SIL Open Font License.
- `images/<colour>/full/`: 40 frames at 720 px, used by the wallpaper.
- `images/<colour>/boot/`: 20 frames at 600 px, used by Plymouth.
- `images/<colour>/logo.png`: the lit logo at 2048 px.
- `images/<colour>/ember.gif`, `preview.mp4`: the sequence as an animation.
- `images/logo-unlit.png`: the unlit logo at 2048 px, the same for every colour.
- `images/colours.gif`, `colours.png`, `lock-screen.png`, `logo-1024.png`, `sequence-strip.png`: the pictures on this page.
- `render/ember.py`: the Blender script that made the frames.

## Rendering the frames again

Blender 5.x, headless, Cycles. The 40 frames take about 9 minutes on a laptop CPU, or about
3 minutes with `DEVICE=GPU` on an Intel Arc GPU (oneAPI).

```
cd render
blender -b -P ember.py -- "$PWD/../images/orange/full" 720 64
DEVICE=GPU PALETTE=violet blender -b -P ember.py -- "$PWD/../images/violet/full" 720 64
DEVICE=GPU PALETTE=ember/blue STAGGER=scatter blender -b -P ember.py -- "$PWD/../images/orange-blue/full" 720 64
```

- `PALETTE`: `ember` (orange), `blue`, `teal` or `violet`; `a+b` mixes two in patches and `a/b`
  sweeps from one to the other. `teal-blue` is `teal+blue`.
- `STAGGER=scatter` fades the panels in one after another in a jumbled order, as the two-colour sets
  do; `STAGGER=1` goes round the C instead.

`ember.py` is the whole scene in one file: it builds the object, steps its glow and renders the
frames. Its header lists the other options.

## Credits

The CachyOS name and logo belong to the CachyOS project. This is an unofficial fan piece and is
not affiliated with or endorsed by CachyOS.
