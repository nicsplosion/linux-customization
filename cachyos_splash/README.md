# cachyos_splash

A boot splash, login screen and lock screen for CachyOS with KDE Plasma 6: the CachyOS "C" built
from layers of dark frosted glass, floating in a void. Its glow dials up from nothing to a
smoulder. The lit cells are the blue facets of the original logo.

![The glow dialling up](images/ember.gif)

The same picture sits behind the login and lock screens, with a matching colour scheme and font:

![The lock screen](images/lock-screen.png)

![The lit logo](images/logo-1024.png)

![The glow sequence](images/sequence-strip.png)

## What it sets up

| Where | What | Command |
|---|---|---|
| Boot splash | Plymouth theme `ember`: fades up on boot, down on shutdown | `sudo ./setup.sh` |
| Login screen | wallpaper plugin `cachy.ember` for Plasma Login Manager, the `Ember` colour scheme and the Chakra Petch font | `sudo ./setup.sh` |
| Lock screen | the same wallpaper plugin, for your user | `./setup.sh --lock` |

Other options:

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
- `images/full/`: 40 frames at 720 px, used by the wallpaper.
- `images/boot/`: 20 frames at 600 px, used by Plymouth.
- `images/logo/`: the logo at 2048 px, lit and unlit.
- `images/ember.gif`, `images/preview.mp4`: the sequence as an animation.
- `images/lock-screen.png`, `images/logo-1024.png`, `images/sequence-strip.png`: the pictures on this page.
- `render/`: the Blender scripts that made the frames.

## Rendering the frames again

Blender 5.x, headless, Cycles on the CPU; about 12 minutes for the 40 frames.

```
cd render
NAME=ember blender -b -P round12.py -- "$PWD/../images/full" /usr/share/fonts/liberation/LiberationSans-Bold.ttf 720 64
```

`round12.py` builds the object and steps its glow; the other scripts are the shape library it imports.

## Credits

The CachyOS name and logo belong to the CachyOS project. This is an unofficial fan piece and is
not affiliated with or endorsed by CachyOS.
