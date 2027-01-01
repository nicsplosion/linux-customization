# linux-customization

Pieces of my Linux desktop setup. Each folder is one self-contained piece with its own README
and a setup script, so you can take one without the rest.

## Contents

### [`cachyos_splash/`](cachyos_splash/)

The CachyOS "C" as a stack of dark frosted glass whose glow dials up from nothing, used as the
boot splash, login screen and lock screen. Six colours, two of them with a panel-by-panel fade.

![The glow dialling up, in every colour](cachyos_splash/images/colours.gif)

| Part | What it is |
|---|---|
| `setup.sh` | installs any or all of the three in the colour you pick, backs up what it replaces, and can revert |
| `plymouth/` | the boot splash: a Plymouth theme that fades up on boot and down on shutdown |
| `wallpaper/` | a Plasma 6 wallpaper plugin for the login and lock screens |
| `colors/`, `fonts/` | the Ember colour scheme and the Chakra Petch font for the login screen |
| `images/` | one folder per colour: the rendered frames, the logo at 2048 px, a GIF and a video of the sequence |
| `render/` | the Blender script that made the frames |

The boot splash works on any distribution with Plymouth; the login and lock screen parts need
KDE Plasma 6. See the folder's README for the commands and requirements.
