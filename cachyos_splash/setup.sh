#!/bin/bash
# Install the Ember look: the glass C whose glow dials up from nothing.
#   ./setup.sh --lock          lock screen only, for this user (no sudo)
#   sudo ./setup.sh            boot splash (Plymouth) + login screen, then rebuild the initramfs
#   sudo ./setup.sh --boot     boot splash only, then rebuild the initramfs (no KDE needed)
#   sudo ./setup.sh --login    login screen only: wallpaper, colours and font (no rebuild)
#   sudo ./setup.sh --test     show the installed splash for 8 seconds (run from a text console)
#   ./setup.sh --revert        put back the lock screen; with sudo, the boot splash and login screen too
#   --colour NAME              with any install: which glow to use (default orange); --colours lists them
# Backups: ~/.local/state/ember/ (lock screen) and /var/backups/ember/ (boot, login).
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
ID=cachy.ember
PLY=/usr/share/plymouth/themes/ember
SYS_WALL=/usr/share/plasma/wallpapers/$ID
LOGIN_CONF=/etc/plasmalogin.conf
LOGIN_HOME=$(getent passwd plasmalogin | cut -d: -f6)
LOGIN_GLOBALS=$LOGIN_HOME/.config/kdeglobals
FONTS=/usr/local/share/fonts/ember
FONT="Chakra Petch"
BAK=/var/backups/ember

need_root() { [ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }; }
COLOUR=orange
IMG() { echo "$HERE/images/$COLOUR"; }
colours() { for d in "$HERE"/images/*/full; do d=${d%/full}; echo "${d##*/}"; done; }
need_frames() { [ -e "$(IMG)/$1" ] || { echo "no frames in $(IMG)/" >&2; exit 1; }; }

# sed script that turns the scheme's four oranges (accent, dim, light, dark) into the chosen colour's
tint() {
  local a d l k
  case "$COLOUR" in
    blue)           a=64,150,255 d=50,105,190 l=120,180,255 k=18,36,72 ;;
    teal|teal-blue) a=40,220,160 d=40,150,115 l=110,235,190 k=14,58,44 ;;
    violet)         a=170,90,255 d=120,70,185 l=200,140,255 k=44,24,72 ;;
    *)              echo; return ;;
  esac
  echo "s/255,106,26/$a/g;s/190,90,40/$d/g;s/255,150,80/$l/g;s/70,34,20/$k/g"
}
# the same for the boot splash's message and password text
tint_text() {
  case "$COLOUR" in
    blue)           echo 's/1\.0, 0\.42, 0\.1)/0.25, 0.59, 1.0)/' ;;
    teal|teal-blue) echo 's/1\.0, 0\.42, 0\.1)/0.16, 0.86, 0.63)/' ;;
    violet)         echo 's/1\.0, 0\.42, 0\.1)/0.67, 0.35, 1.0)/' ;;
    *)              echo ;;
  esac
}

# copy the wallpaper plugin and its 40 frames to $1
put_wallpaper() {
  need_frames full/ember-000.png
  rm -rf "$1"
  mkdir -p "$1/contents/images"
  cp -r "$HERE/wallpaper/$ID/." "$1/"
  cp "$(IMG)"/full/ember-*.png "$1/contents/images/"
}

install_lock() {
  [ "$(id -u)" != 0 ] || { echo "--lock is per user: run it without sudo" >&2; exit 1; }
  local state=$HOME/.local/state/ember rc=$HOME/.config/kscreenlockerrc
  mkdir -p "$state"
  [ -e "$state/kscreenlockerrc" ] || { [ -e "$rc" ] && cp -p "$rc" "$state/kscreenlockerrc" || touch "$state/kscreenlockerrc"; }
  put_wallpaper "$HOME/.local/share/plasma/wallpapers/$ID"
  kwriteconfig6 --file kscreenlockerrc --group Greeter --key WallpaperPlugin "$ID"
  echo "==> lock screen wallpaper set to Ember ($COLOUR)"
}

# write the Ember colour scheme and font into the login screen's own settings (its kdeglobals),
# leaving the desktop's alone. "Apply Plasma Settings" in System Settings > Login Screen overwrites this.
login_look() {
  [ -n "$LOGIN_HOME" ] || { echo "no plasmalogin user: skipping login colours and font" >&2; return; }
  install -d -m 755 "$FONTS"
  install -m 644 "$HERE"/fonts/*.ttf "$FONTS/"
  fc-cache -f "$FONTS"
  install -d -o plasmalogin -g plasmalogin "$LOGIN_HOME/.config"
  if [ ! -e "$BAK/kdeglobals" ]; then
    [ -e "$LOGIN_GLOBALS" ] && cp -p "$LOGIN_GLOBALS" "$BAK/kdeglobals" || touch "$BAK/kdeglobals.none"
  fi
  local group="" key value
  while IFS= read -r line; do
    case "$line" in
      "["*"]") group=${line#[}; group=${group%]} ;;
      *=*)
        [ "$group" = General ] && continue
        key=${line%%=*}; value=${line#*=}
        # a nested group such as Colors:Header][Inactive becomes two --group options
        if [ "${group#*][}" != "$group" ]; then
          kwriteconfig6 --file "$LOGIN_GLOBALS" --group "${group%%][*}" --group "${group#*][}" --key "$key" "$value"
        else
          kwriteconfig6 --file "$LOGIN_GLOBALS" --group "$group" --key "$key" "$value"
        fi ;;
    esac
  done < <(sed "$(tint)" "$HERE/colors/Ember.colors")
  kwriteconfig6 --file "$LOGIN_GLOBALS" --group General --key ColorScheme Ember
  for k in font menuFont toolBarFont; do
    kwriteconfig6 --file "$LOGIN_GLOBALS" --group General --key $k "$FONT,11,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"
  done
  kwriteconfig6 --file "$LOGIN_GLOBALS" --group General --key smallestReadableFont "$FONT,9,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"
  chown plasmalogin:plasmalogin "$LOGIN_GLOBALS"
  echo "==> login screen colours (Ember, $COLOUR) and font ($FONT) set in $LOGIN_GLOBALS"
}

install_login() {
  mkdir -p "$BAK"
  [ -e "$BAK/plasmalogin.conf" ] || cp -p "$LOGIN_CONF" "$BAK/plasmalogin.conf"
  put_wallpaper "$SYS_WALL"
  chmod -R a+rX "$SYS_WALL"
  kwriteconfig6 --file "$LOGIN_CONF" --group Greeter --key WallpaperPluginId "$ID"
  echo "==> login screen wallpaper set to Ember, $COLOUR ($LOGIN_CONF)"
  login_look
}

install_plymouth() {
  need_frames boot/ember-00.png
  mkdir -p "$BAK"
  [ -e "$BAK/plymouth-theme" ] || plymouth-set-default-theme > "$BAK/plymouth-theme"
  rm -rf "$PLY"
  install -d -m 755 "$PLY"
  install -m 644 "$HERE"/plymouth/ember/* "$(IMG)"/boot/ember-*.png "$PLY/"
  sed -i "$(tint_text)" "$PLY/ember.script"
  plymouth-set-default-theme ember
  echo "==> boot splash set to ember, $COLOUR (was $(cat "$BAK/plymouth-theme"))"
}

rebuild() {
  if command -v limine-mkinitcpio > /dev/null; then
    echo "==> rebuilding the initramfs and Limine entries (limine-mkinitcpio)"
    limine-mkinitcpio
  elif command -v mkinitcpio > /dev/null; then
    echo "==> rebuilding the initramfs (mkinitcpio -P)"
    mkinitcpio -P
  else
    echo "!! rebuild your initramfs by hand so the new boot splash is included" >&2
  fi
}

ACTION=""
while [ $# -gt 0 ]; do
  case "$1" in
    --colour|--color)
      COLOUR=${2:-}; shift
      [ -d "$HERE/images/$COLOUR/full" ] || { echo "no colour '$COLOUR'; choose from: $(colours | tr '\n' ' ')" >&2; exit 2; } ;;
    --colours|--colors) colours; exit 0 ;;
    *) [ -z "$ACTION" ] || { echo "one action at a time" >&2; exit 2; }; ACTION=$1 ;;
  esac
  shift
done

case "$ACTION" in
  "")
    need_root; install_login; install_plymouth; rebuild ;;
  --lock)
    install_lock ;;
  --boot)
    need_root; install_plymouth; rebuild ;;
  --login)
    need_root; install_login ;;
  --test)
    need_root
    plymouthd --no-daemon --debug-file=/tmp/plymouth-test.log &
    sleep 1
    plymouth --show-splash
    for i in 1 2 3 4 5 6 7 8; do plymouth --update=test$i; sleep 1; done
    plymouth --quit
    echo "log: /tmp/plymouth-test.log" ;;
  --revert)
    if [ "$(id -u)" != 0 ]; then
      state=$HOME/.local/state/ember
      if [ -e "$state/kscreenlockerrc" ]; then
        cp -p "$state/kscreenlockerrc" "$HOME/.config/kscreenlockerrc"
        rm -rf "$state/kscreenlockerrc" "$HOME/.local/share/plasma/wallpapers/$ID"
        echo "==> lock screen restored"
      fi
      echo "(run with sudo to restore the boot splash and login screen)"
    else
      if [ -e "$BAK/plasmalogin.conf" ]; then
        cp -p "$BAK/plasmalogin.conf" "$LOGIN_CONF"
        rm -rf "$BAK/plasmalogin.conf" "$SYS_WALL"
        echo "==> login screen restored"
      fi
      if [ -e "$BAK/kdeglobals" ]; then
        cp -p "$BAK/kdeglobals" "$LOGIN_GLOBALS"; rm -f "$BAK/kdeglobals"
      elif [ -e "$BAK/kdeglobals.none" ]; then
        rm -f "$LOGIN_GLOBALS" "$BAK/kdeglobals.none"
      fi
      rm -rf "$FONTS"
      if [ -e "$BAK/plymouth-theme" ]; then
        plymouth-set-default-theme "$(cat "$BAK/plymouth-theme")"
        rm -rf "$PLY" "$BAK/plymouth-theme"
        echo "==> boot splash restored"
        rebuild
      fi
    fi ;;
  *)
    echo "usage: $0 [--lock|--boot|--login|--test|--revert] [--colour NAME] | --colours" >&2; exit 2 ;;
esac
