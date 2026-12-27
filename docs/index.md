# chilichip CLI

`chilichip` is one command for everything you do with a ChiliChip console from your computer:

| Job | Command | What it does |
| --- | ------- | ------------ |
| Keep the console current | [`chilichip update`](update.md) | Installs the latest loader, home screen and Bitsy player. Games and saves stay. |
| Put games on it | [`chilichip install game.blit`](games.md) | Installs `.blit` games and `.bitsy` files over USB, no drive copying. |
| Start a game | [`chilichip new space-cat`](projects.md) | Makes a new game from the ChiliChip template. |
| Play it | [`chilichip run`](projects.md#run) | Builds the game and starts it on your computer or on the console. |
| Share it | [`chilichip publish`](publish.md) | Uploads a build to Chili Platform, where it is reviewed. |

Run `chilichip` with no command to open the [TUI](tui.md), which does the same jobs with menus:

![The TUI's Console tab: the connected console, its installed games, and buttons to install, launch and delete](assets/screenshots/tui-console.svg){ .tui }

## Quick start

```bash
pipx install https://github.com/chili-chip/chilichip-cli/releases/download/v0.9.0/chilichip-0.9.0-py3-none-any.whl
chilichip update                      # bring the console up to date
chilichip new space-cat && cd space-cat
chilichip run                         # play it on your computer
chilichip run --console               # play it on the console
```

See [Install](install.md) for the details, including the USB permission step on Linux.

## How it fits together

```mermaid
flowchart LR
    you([You]) --> cli[chilichip<br/>CLI or TUI]
    cli -- GitHub releases --> gh[(32blit-sdk<br/>citsy-32blit)]
    cli -- cmake --> build[Your game<br/>out/build/...]
    cli -- USB serial --> loader[Console loader]
    cli -- UF2 copy --> bootsel[RP2350 BOOTSEL drive]
    loader --> flash[(Games in flash)]
    loader --> drive[(CHILICHIP drive<br/>saves, .bitsy files)]
```

* **Firmware** comes from the latest [32blit-sdk release](https://github.com/chili-chip/32blit-sdk/releases) (loader and home screen) and the latest [citsy-32blit release](https://github.com/chili-chip/citsy-32blit/releases) (Bitsy player).
* **Games** go over USB serial to the loader, the same way `32blit install` works.
* **Builds** use the CMake presets in the [game template](https://github.com/chili-chip/game-template).

## The 32blit command

`chilichip` is a fork of [32blit-tools](https://github.com/32blit/32blit-tools). Installing it also gives you the `32blit` command, which the SDK's CMake files call to pack images, fonts and maps into your game. See [The 32blit asset tools](32blit.md). All credit for the original tools goes to Pimoroni and the [32blit-tools contributors](https://github.com/32blit/32blit-tools/graphs/contributors), among them Philip Howard, Charlie Birks and Alistair Buxton. Their MIT licence and copyright notice are kept in [LICENSE](https://github.com/chili-chip/chilichip-cli/blob/main/LICENSE).

## Related docs

* [chilichip console SDK](https://sdk.chilichip.eu/): how to write games.
* [chili game SDK](https://game-sdk.chilichip.eu/): menus, scenes, saves and music for your game.
* [Flashing and the loader](https://sdk.chilichip.eu/console/flashing/): the manual way to do what `chilichip update` does.
