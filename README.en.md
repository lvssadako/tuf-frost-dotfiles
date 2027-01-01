<h1 align="center"><img src="docs/brand/banner.webp" width="100%" alt="TUF Frost · Fedora dotfiles"></h1>

<p align="center">
  <img src="docs/brand/stack.svg" width="494" alt="Fedora 45 · Hyprland · QuickShell · Lucid 1.21.2">
</p>

<p align="center">
  <strong>One desktop, four modes in Lucid.</strong><br>
  Nine modules for customizing Fedora on the ASUS TUF Gaming A16.
</p>

<p align="center">
  <a href="README.md">Español</a>　·　
  <a href="#previews">Gallery</a>　·　
  <a href="#installation">Installation</a>　·　
  <a href="#modules">Modules</a>　·　
  <a href="docs/recuperacion.md#atajos">Shortcuts (ES)</a>　·　
  <a href="#restore">Restore</a>
</p>

## Previews

### Frost Suite 1.1

Miku, Asuka and Rei now have their own control center, game library, Spotifast skin and compact performance bar. The previews use sample data.

![Controls](docs/previews/modes-controls.jpg)

![Performance bar](docs/previews/modes-hud.png)

Choose **Displays → Workspaces → Primary** to place workspace 1 and four of the six visible workspaces on the main display. The remaining two go to the other screen. Split keeps manual assignments.

![Live wallpaper selection](docs/previews/modes-live.png)

Each profile has 15 stills and 15 live wallpapers. Each set includes 12 web entries and three originals. Original videos are silent landscapes at 1920 × 1200. Download individual Full HD videos in **Live** or run the following after installation. You need curl, FFmpeg and ffprobe. Previously installed Teto videos are reused. Third-party media is downloaded to your personal cache.

    python3 ~/.local/share/tuf-kasane-teto/teto.py sync-live

### Frost Modes

**1** Kasane Teto　·　**2** Hatsune Miku　·　**3** Asuka Langley　·　**4** Rei Ayanami

Switch Lucid’s palette and wallpaper in one window. Each mode remembers your selection. Press **0** to restore the previous desktop, including Nagi if it was active.

[![Frost Modes showing all four palettes and the offline Teto gallery](docs/previews/modes.webp)](#wallpapers)

[Install the selector and complete the 60-wallpaper collection](#wallpapers)

### Desktop and player

| Fuji · Global mode | Kasane Teto · Midnight Glass |
| :---: | :---: |
| [![Mount Fuji at dusk with the Lucid bar and player open](docs/previews/fuji.webp)](docs/previews/fuji.webp) | [![Kasane Teto in Tokyo with Lucid’s crimson player and visualizer](docs/previews/teto.webp)](docs/previews/teto.webp) |
| Lavender glass and compact controls | Crimson accents and panoramic artwork |

Open either screenshot for the full-size view. These previews use a QuickShell test session with sample playback and system data.

### Lucid Gaming 1.5

Press **Super + G** to open the library. The sidebar starts expanded in Global and collapsed in Teto. Each theme remembers your choice. Use **−** and **+** to resize the covers or double-click one to see details.

| Global · Steam and Epic library | Teto · Compact sidebar |
| :---: | :---: |
| [![Glacier library with eight columns and full sidebar](docs/previews/gaming-fuji.webp)](docs/previews/gaming-fuji.webp) | [![Teto library with Silver Palace selected](docs/previews/gaming-teto.webp)](docs/previews/gaming-teto.webp) |
| **Final Fantasy VII Remake Intergrade · Steam** | **Silver Palace · Epic Games / Heroic** |
| [![Steam details with achievements and performance](docs/previews/game-fuji.webp)](docs/previews/game-fuji.webp) | [![Epic game details with Heroic launcher information](docs/previews/game-teto.webp)](docs/previews/game-teto.webp) |

Play history, counts and progress are examples. Artwork comes from local client caches. [Set up Steam, Heroic and external drives (ES)](docs/gaming.md).

<details>
<summary><strong>Context menu and collections</strong></summary>

Right-click a cover to play, open details, add a favorite, organize collections or mark a game for later.

[![Context menu in the Teto library](docs/previews/game-menu.webp)](docs/previews/game-menu.webp)

</details>

### Performance overlay · Alt + R

Check FPS, 1% lows, frame time and resource usage. Press **Alt + R** again to hide the overlay. Screenshots show a Vulkan test. A dash means a reading was unavailable.

<p align="center">
  <img src="docs/previews/hud-fuji.png" width="38%" alt="HUD Global · Fuji">
  <img src="docs/previews/hud-teto.png" width="38%" alt="HUD Teto · Midnight Glass">
</p>

For FPS in Steam and Heroic Flatpaks, install the [64-bit and 32-bit Vulkan layers (ES)](docs/performance.md).

### Control center · TUF Frost Voice 1.1

Choose **Directo** for an unfiltered microphone or **Voz A16** for voice processing. Click the label to adjust input level or the large button to mute. Switching playback modes keeps the microphone profile in place.

<p align="center">
  <a href="docs/previews/voz.png"><img src="docs/previews/voz.png" width="80%" alt="Independent microphone presets and level in Fuji and Teto"></a>
</p>

After installing the `lucid` and `audio` modules, save your EasyEffects input settings, run `touch ~/.config/tuf-frost/voz-a16.activa` and sign in again. **Voz A16** uses RNNoise, EQ, compression and limiting. Global bypass affects both pipelines. [Voice setup and recovery (ES)](docs/voz.md).

<details>
<summary><strong>Kitty · Fuji 1.2</strong></summary>

The Fuji artwork tracks the greeting’s cells, scrolls with the text and disappears when you clear the terminal. This preview uses the module’s greeting and palette with sample data.

[![Fuji greeting with the prompt below the artwork](docs/previews/kitty.png)](docs/previews/kitty.png)

</details>

<details>
<summary><strong>Kasane Teto · Browse the nine included wallpapers</strong></summary>

![Wallpaper picker with the nine illustrations included in the repository](docs/previews/selector.webp)

[Switch wallpapers and import videos](#wallpapers)

</details>

<details>
<summary><strong>Spotifast · Preview the mini player and six color palettes</strong></summary>

| Teto 0401 | Color themes |
| :---: | :---: |
| [![Mini player with three Teto backgrounds and visualizers](docs/Spotifast-Teto-Vista.png)](docs/Spotifast-Teto-Vista.png) | [![Fuji, Frost and Teto color palettes](docs/Spotifast-Paletas.png)](docs/Spotifast-Paletas.png) |

[Configure Spotifast](#spotifast)

</details>

## Installation

TUF Frost configures your user account. Start with **Python 3.11 or later**, **Hyprland with Lua**, QuickShell, PipeWire and WirePlumber. For a clean install or different hardware, check the [dependencies and ASUS settings (ES)](docs/recuperacion.md). The display scripts assume `eDP-1` and `HDMI-A-1`. Check your display names with `hyprctl monitors`.

### Review the plan

Run these commands as a regular user without `sudo`. The diagnostic lists available tools. The plan shows what would change without applying anything.

```bash
git clone https://github.com/lvssadako/tuf-frost-dotfiles.git
cd tuf-frost-dotfiles
./frost doctor
./frost plan -v
```

If you downloaded the ZIP and lost the executable bit, use `python3 frost` in place of `./frost`.

### Choose an installation

Close Spotifast and RustyFiles. If Teto is active, select **Restaurar escritorio**. Choose **one** of the following options and save the backup ID.

**Lucid, Teto and Kitty** on an existing Hyprland desktop, including the audio dependency.

```bash
./frost install lucid teto kitty
```

**Full desktop** with all nine modules, autostart and laptop key bindings.

```bash
./frost install
```

Log back into Hyprland. Before activating Teto for the first time, [choose a global wallpaper (ES)](docs/recuperacion.md#aplicar-sin-perder-los-ajustes-locales) so Lucid can restore it later.

## Modules

Pass any combination of module names to `./frost plan` to preview the changes, then use the same names with `./frost install` to apply them.

| Module | What it configures |
| --- | --- |
| [`lucid`](modules/lucid/) | Bar, control center 1.1, widgets, MPRIS player, glass effect and Matugen |
| [`teto`](modules/teto/) | Frost Modes, four palettes, gallery and desktop restoration |
| [`hyprland`](modules/hyprland/) | Lua configuration, window management, ASUS keys, shortcuts and startup |
| [`audio`](modules/audio/) | Eight output profiles, two microphone profiles, mixer and game detection |
| [`spotifast`](modules/spotifast/) | Six palettes, Frost Auto, Teto 0401 mini player and three MilkDrop visualizers |
| [`kitty`](modules/kitty/) | Fuji theme, Bash, Fish and optional Starship integration |
| [`hdmi`](modules/hdmi/) | TV wallpaper on `HDMI-A-1` and a user service |
| [`gtk`](modules/gtk/) | Colors and window decorations for GTK 3 and 4 |
| [`rustyfiles`](modules/rustyfiles/) | File manager layout, icons and appearance |

The installer adds `audio` when you select `lucid`. Both `hdmi` and `hyprland` include `lucid`. You can install `teto` on its own if you already use Lucid.

## Steam and Epic Games library

Press **Super + G** or open **TUF Frost Gaming**. The [Lucid library](docs/gaming.md) follows the Fuji and Kasane Teto themes. Search your Steam library and the Epic Games catalog cached by Heroic, organize collections and view game details, playtime and cached achievements. Disconnected drives are listed separately.

## Wallpapers

Start with a global wallpaper selected in Lucid and `awww` running. Run these commands from the repository root. The module keeps the name `teto` for shortcut compatibility. The second command uses `curl` and ImageMagick 7 to import the external artwork for personal use.

```bash
./frost install teto
python3 ~/.local/share/tuf-kasane-teto/teto.py sync
```

Find **Frost Modes** in your launcher. Click a character or press **1–4**. Scroll or press **Page Up / Page Down** to browse. Click a thumbnail to apply it or right-click web artwork to open its source. Press **0** to restore the desktop and **Esc** to close.

Each full collection contains **12 web wallpapers and 3 AI-generated images**. Git includes the generated art and the [source and credit list](modules/teto/.local/share/tuf-kasane-teto/web.json). Downloads stay in `~/.local/share/tuf-frost/mode-art/`. If any are unavailable, repeat `sync` and reopen the picker. **My wallpapers** keeps your local extras, including Teto videos, separate from these counts.

```bash
python3 ~/.local/share/tuf-kasane-teto/teto.py miku
python3 ~/.local/share/tuf-kasane-teto/teto.py next
python3 ~/.local/share/tuf-kasane-teto/teto.py off
```

<details>
<summary><strong>Import three optional third-party wallpapers and four videos</strong></summary>

The classic Teto gallery includes nine illustrations. The other seven items stay in `privado/`, outside Git. The picker hides missing files and keeps their original numbering. See [sources and credits (ES)](docs/creditos.md).

If your account already has all 16 wallpapers, run `./frost media` before installing the module. On another computer, import your own archive.

```bash
./frost media /path/to/TUF-Teto.zip
./frost install teto
```

</details>

## Spotifast

Use **Ctrl + M** to switch between the library and the mini player. To follow Lucid’s colors, choose **Frost Auto** and [enable the user service (ES)](docs/recuperacion.md#activaciones-opcionales).

The main window’s glass effect and background require [building the modified Spotifast 0.19.0 (ES)](spotifast/README.md). The guide covers the Rust patch, tests and projectM fix for Fedora.

## Restore

The installer backs up affected files under `~/.local/state/tuf-dotfiles/ID/`. Replace `ID` with the identifier printed during installation. Restore the newest backup first if you ran multiple installations.

```bash
./frost restore ID
```

Restoration stops if files have changed since installation. Follow the [recovery guide (ES)](docs/recuperacion.md) to retain newer edits and disable optional services.

<details>
<summary><strong>Maintenance and tests</strong></summary>

Stage new paths with `git add` and rebuild `files.txt` with `python3 scripts/index.py`. Test the installer, both Lucid modes and the player layout.

```bash
python3 -m unittest discover -s tests -v
bash tests/lucid.sh
python3 spotifast/compilar.py --prueba
```

</details>

### Privacy and credits

The repository stores selected preferences. Keep credentials, history, location data, caches, backups and `privado/` out of Git. Review your files before publishing a fork.

[Lucid](modules/lucid/.config/quickshell/LICENSE) and [Spotifast](spotifast/LICENSE) retain their MIT licenses. Fonts include their OFL notices. [Illustrations and wallpapers (ES)](docs/creditos.md) retain their own terms of use. TUF Frost is an independent personal project.

---

<p align="center">
  <img src="docs/brand/logo.svg" width="68" alt="TUF Frost logo"><br>
  <a href="docs/brand/logo.svg">SVG logo</a> · <a href="docs/brand/logo.png">PNG logo</a> · <a href="docs/brand/banner.webp">Banner</a> · <a href="docs/brand/social.jpg">Social preview</a>
</p>
