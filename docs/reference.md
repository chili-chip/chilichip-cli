# Commands

Every command has `--help`. Errors print one line starting with `Error:` and exit with code 1.

| Command | Options | What it does |
| ------- | ------- | ------------ |
| `chilichip` | `--version`, `--help` | Opens the [TUI](tui.md). |
| [`chilichip update`](update.md) | `--factory`, `--force`, `--yes` | Installs the latest loader, home screen and Bitsy player. |
| [`chilichip install FILE...`](games.md#install) | `--launch` | Installs `.blit` games, `.bitsy` and `.beat` files. |
| [`chilichip install --from-platform GAME...`](platform.md#install-from-the-library) | `--all`, `--launch`, `--platform` | Downloads games from your Chili Platform library and installs them. |
| [`chilichip login`](platform.md#link-this-computer) | `--name`, `--platform` | Links this computer to your Chili Platform account with a code. |
| [`chilichip library`](platform.md#see-your-library) | `--platform` | Lists the games in your library. |
| [`chilichip logout`](platform.md#unlink) | `--platform` | Forgets the link on this computer. |
| [`chilichip list`](games.md#list) | | Lists the loader version and installed games. |
| [`chilichip launch TITLE`](games.md#launch) | | Starts an installed game. |
| [`chilichip delete TITLE`](games.md#delete) | `--yes` | Deletes an installed game. Saves stay. |
| [`chilichip new NAME`](projects.md#new) | `--template game\|rpg`, `--author` | Makes a new game from a template. |
| [`chilichip build`](projects.md#build) | `--desktop` (default), `--console` | Builds the game in the current folder. |
| [`chilichip run`](projects.md#run) | `--desktop` (default), `--console` | Builds and starts the game. |
| [`chilichip publish FILE`](publish.md#upload-a-build) | `--game ID`, `--note`, `--platform` | Uploads a `.blit` build of your C++ game to Chili Platform. |
| [`chilichip builds`](publish.md#see-the-review) | `--game ID`, `--platform` | Lists the game's builds and their review status. |
| [`chilichip set-live NUMBER`](publish.md#test-it-then-go-live) | `--game ID`, `--platform` | Puts an approved build on testing. |
| [`chilichip doctor`](doctor.md) | | Checks tools, SDKs and the console. |

## Environment variables

| Variable | Effect |
| -------- | ------ |
| `CHILICHIP_PLATFORM_URL` | The Chili Platform address for `login`, `library`, `logout`, `install --from-platform`, `publish`, `builds` and `set-live`. Default `https://platform.chilichip.eu`. |
| `CHILI_PLATFORM_TOKEN` | The [upload token](publish.md#before-the-first-upload) for `publish`, `builds` and `set-live`. |
| `GITHUB_TOKEN` | Sent to the GitHub API by `update`, to avoid the rate limit of 60 requests an hour. Any token works; it needs no scopes. |

## Files

| Path | What |
| ---- | ---- |
| `<app dir>/cache/` | Downloaded firmware, see [Where the downloads go](update.md#where-the-downloads-go). |
| `<app dir>/cache/platform/` | Games downloaded from Chili Platform. |
| `<app dir>/platform.json` | The device token from `chilichip login`, one per platform address. Only you can read it. |
| `out/build/linux/`, `out/build/vgc-blit/` | Build folders inside a game, made by `build` and `run`. |

## Exit codes

| Code | Meaning |
| ---- | ------- |
| 0 | Done. |
| 1 | An error with a message, or `doctor` found something missing. |
| 2 | Wrong options (from the command line parser). |
