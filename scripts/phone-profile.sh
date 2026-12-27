#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
# Save apps and basic settings of an Android phone to text files, and put them
# back after a flash or on another phone. Data inside the apps is NOT saved.
#
#   phone-profile.sh save    phone -> files (only reads the phone)
#   phone-profile.sh diff    show what "apply" would do (only reads the phone)
#   phone-profile.sh apply   files -> phone (asks first)
set -euo pipefail

dir=$(cd "$(dirname "$0")/../profile" && pwd)
apps=$dir/apps.txt
settings=$dir/settings.txt

# Only these settings are saved, so no IDs or account data end up in the files.
keys="
system screen_brightness
system screen_brightness_mode
system screen_off_timeout
system accelerometer_rotation
system font_scale
system time_12_24
system haptic_feedback_enabled
system sound_effects_enabled
system lockscreen_sounds_enabled
system status_bar_show_battery_percent
secure ui_night_mode
secure navigation_mode
secure sysui_nav_bar_inverse
secure doze_always_on
secure long_press_timeout
secure lock_screen_show_notifications
secure charging_sounds_enabled
global window_animation_scale
global transition_animation_scale
global animator_duration_scale
global stay_on_while_plugged_in
global auto_time
global auto_time_zone
lineage_system status_bar_clock
lineage_system status_bar_battery_style
lineage_system qs_quick_pulldown
lineage_system double_tap_sleep_gesture
lineage_system navigation_bar_hint
lineage_system navigation_bar_menu_arrow_keys
lineage_secure volume_panel_on_left
lineage_secure qs_show_brightness_slider
"

# setting get|put SPACE KEY [VALUE]. "lineage_..." is LineageOS's own store.
setting() {
  local action=$1 space=$2; shift 2
  case $space in
    lineage_*) phone settings --lineage "$action" "${space#lineage_}" "$@" ;;
    *) phone settings "$action" "$space" "$@" ;;
  esac
}
phone() { adb shell "$@" </dev/null | tr -d '\r'; }
entries() { sed 's/#.*//' "$1" | awk 'NF'; }
installed() { phone pm list packages -3 | sed 's/^package://' | sort; }

missing_apps() {
  comm -23 <(entries "$apps" | awk '{print $1}' | sort -u) <(installed)
}

# Print "namespace key value" for each saved setting that differs on the phone.
changed_settings() {
  local space key value
  while read -r space key value; do
    if ! [[ $space =~ ^(lineage_)?(system|secure|global)$ && $key =~ ^[a-z0-9_]+$ &&
            $value =~ ^[A-Za-z0-9._-]+$ ]]; then
      echo "skipped, not a simple setting: $space $key $value" >&2
    elif [ "$(setting get "$space" "$key")" != "$value" ]; then
      echo "$space $key $value"
    fi
  done < <(entries "$settings")
}

save() {
  local list new space key value
  list=$(installed)
  touch "$apps"
  # Add new apps only, so your own comments and order are kept.
  new=$(comm -13 <(entries "$apps" | awk '{print $1}' | sort -u) <(echo "$list"))
  [ -z "$new" ] || echo "$new" >> "$apps"
  {
    echo "# Written by scripts/phone-profile.sh save. You can edit the values."
    while read -r space key; do
      [ -n "$space" ] || continue
      value=$(setting get "$space" "$key")
      [ "$value" = null ] || [ -z "$value" ] || echo "$space $key $value"
    done <<< "$keys"
  } > "$settings.new"
  mv "$settings.new" "$settings"
  echo "saved: $(entries "$apps" | wc -l) apps, $(entries "$settings" | wc -l) settings"
}

show_diff() {
  echo "Apps to install:"; missing_apps | sed 's/^/  /'
  echo "Settings to change:"; changed_settings | sed 's/^/  /'
}

apply() {
  local answer app space key value
  show_diff
  read -rp "Apply this to the connected phone? [y/N] " answer
  [ "$answer" = y ] || { echo "nothing changed"; exit 0; }
  while read -r space key value; do
    [ -n "$space" ] || continue
    setting put "$space" "$key" "$value"
  done <<< "$(changed_settings)"
  # F-Droid checks and updates the apps itself, so only open each app's page.
  if ! installed | grep -qx org.fdroid.fdroid; then
    echo "Install F-Droid from https://f-droid.org first, then run this again."
    exit 1
  fi
  for app in $(missing_apps); do
    [[ $app =~ ^[A-Za-z0-9._]+$ ]] || continue
    phone am start -a android.intent.action.VIEW -p org.fdroid.fdroid \
      -d "https://f-droid.org/packages/$app/" >/dev/null
    read -rp "Tap Install for $app on the phone, then press Enter. "
  done
  echo "done; restart the phone so that every setting is used"
}

[ $# -eq 1 ] || { sed -n '4,10p' "$0"; exit 2; }
[ "$(adb get-state 2>/dev/null)" = device ] || { echo "no phone found" >&2; exit 1; }
case $1 in
  save) save ;;
  diff) show_diff ;;
  apply) apply ;;
  *) sed -n '4,10p' "$0"; exit 2 ;;
esac
