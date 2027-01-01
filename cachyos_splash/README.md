# cachyos_splash

A boot splash, login screen and lock screen for CachyOS with KDE Plasma 6: the CachyOS "C" built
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
| `orange-blue` | orange at the lower left through pink to blue at the top | panel by panel, round the C, then the dots |
| `orange-blue-scatter` | the same | panel by panel, in a jumbled order |
| `teal-blue` | teal and blue in patches, the original logo's colours | panel by panel, round the C, then the dots |
| `teal-blue-scatter` | the same | panel by panel, in a jumbled order |

With `blue`, `teal`, `violet` and `teal-blue`, the login screen's accent colour and the boot
splash's message text follow the glow. The two `orange-blue` ones keep the orange accent.

## What it sets up

| Where | What | Command |
|---|---|---|
| Boot splash | Plymouth theme `ember`: fades up on boot, down on shutdown | `sudo ./setup.sh` |
| Login screen | wallpaper plugin `cachy.ember` for Plasma Login Manager, the `Ember` colour scheme and the Chakra Petch font | `sudo ./setup.sh` |
| Lock screen | the same wallpaper plugin, for your user | `./setup.sh --lock` |

Other options:

- `--colour NAME`: add to any of the install commands, for example `./setup.sh --lock --colour violet`.
- `sudo ./setup.sh --login`: login screen only, without rebuilding the initramfs.
- `sudo ./setup.sh --test`: show the installed splash for 8 seconds (run it from a text console).
- `./setup.sh --revert`: put back the lock screen; with `sudo`, the boot splash and login screen too.

The script backs up what it replaces in `~/.local/state/ember/` and `/var/backups/ember/`.

## Requirements

- Plymouth with the `script` plugin, and `plymouth` in your initramfs hooks.
- KDE Plasma 6 (`kwriteconfig6`). The login screen part is for Plasma Login Manager, not SDDM.
- `limine-mkinitcpio` or `mkinitcpio` to rebuild the initramfs.

Made and tested on one CachyOS laptop. The login screen settings rely on Plasma Login Manager's
config keys as of Plasma 6.8; "Apply Plasma Settings" in System Settings > Login Screen
overwrites the colours and font.

## Contents

- `setup.sh`: the installer.
- `plymouth/ember/`: the Plymouth theme.
- `wallpaper/cachy.ember/`: the Plasma wallpaper plugin. It plays once each time it appears, then holds.
- `colors/Ember.colors`: near-black with an ember orange accent (derived from Breeze Dark).
- `fonts/`: Chakra Petch, under the SIL Open Font License.
- `images/<colour>/full/`: 40 frames at 720 px, used by the wallpaper.
- `images/<colour>/boot/`: 20 frames at 600 px, used by Plymouth.
- `images/<colour>/logo.png`: the lit logo at 2048 px (the `-scatter` ones share their base colour's).
- `images/<colour>/ember.gif`, `preview.mp4`: the sequence as an animation.
- `images/logo-unlit.png`: the unlit logo at 2048 px, the same for every colour.
- `images/colours.gif`, `colours.png`, `lock-screen.png`, `logo-1024.png`, `sequence-strip.png`: the pictures on this page.
- `render/`: the Blender scripts that made the frames.

## Rendering the frames again

Blender 5.x, headless, Cycles. The 40 frames take about 9 minutes on a laptop CPU, or about
3 minutes with `DEVICE=GPU` on an Intel Arc GPU (oneAPI).

```
cd render
F=/usr/share/fonts/liberation/LiberationSans-Bold.ttf
NAME=ember blender -b -P round12.py -- "$PWD/../images/orange/full" $F 720 64
DEVICE=GPU PALETTE=violet NAME=ember blender -b -P round12.py -- "$PWD/../images/violet/full" $F 720 64
DEVICE=GPU PALETTE=ember/blue STAGGER=1 NAME=ember blender -b -P round12.py -- "$PWD/../images/orange-blue/full" $F 720 64
```

- `PALETTE`: `ember` (orange), `blue`, `teal` or `violet`; `a+b` mixes two in patches and `a/b`
  sweeps from one to the other. `teal-blue` is `teal+blue`.
- `STAGGER=1` fades the panels in one after another round the C; `STAGGER=scatter` jumbles the order.

`round12.py` builds the object and steps its glow; the other scripts are the shape library it imports.

## Credits

The CachyOS name and logo belong to the CachyOS project. This is an unofficial fan piece and is
not affiliated with or endorsed by CachyOS.
