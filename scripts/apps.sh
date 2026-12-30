#!/usr/bin/env bash
# Opcional. Cambiar únicamente estas asociaciones del usuario.
set -eu
for entry in app.zen_browser.zen.desktop rustyfiles.desktop; do
    found=0
    for d in "$HOME/.local/share" "$HOME/.local/share/flatpak/exports/share" /var/lib/flatpak/exports/share /usr/share /usr/local/share; do
        if test -f "$d/applications/$entry"; then found=1; break; fi
    done
    if test "$found" != 1; then echo "No se encontró $entry"; exit 1; fi
done
xdg-mime default app.zen_browser.zen.desktop text/html x-scheme-handler/http x-scheme-handler/https
xdg-mime default rustyfiles.desktop inode/directory
