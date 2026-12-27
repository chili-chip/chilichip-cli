# Publish a game

`chilichip publish` uploads a `.blit` build of your C++ game to [Chili Platform](https://platform.chilichip.eu), from your computer or from CI. A reviewer checks every build before players can get it. The whole path from a finished game to players is in the SDK's [Publishing a game](https://sdk.chilichip.eu/guides/publishing/) guide.

## Before the first upload

1. On the website, open [C++ games](https://platform.chilichip.eu/sdk-games) and make a game. Its page has an address like `https://platform.chilichip.eu/sdk-games/12`. The number at the end is the game's id.
2. On that page, under **Upload tokens for CI**, make a token and copy it. It starts with `chu_` and is shown once.
3. Put the token in the `CHILI_PLATFORM_TOKEN` environment variable. In a terminal you can also leave it out: `publish` then asks for it and doesn't show what you paste.

`chilichip login` is not enough to upload: that link only reads your library. An upload token works for one game. It can upload builds, read them and set an approved build live on testing, and nothing else. If it leaks, press **Revoke** on the game's page.

There is no option for the token, because command lines end up in the shell history.

## Upload a build

```console
$ chilichip build --console
$ chilichip publish out/build/vgc-blit/space-cat.blit --game 12 --note "New level"
Space Cat v1.1.0 by ada, API 0.6
Space Cat v1.1.0 is build 3: waiting for review.
See it at https://platform.chilichip.eu/sdk-games/12 or with: chilichip builds --game 12
```

* `--note` says what changed. You and the reviewer see it. The platform takes 500 characters; a longer note is cut.
* The template's presets make Debug builds. For players, upload a [Release build](https://sdk.chilichip.eu/guides/publishing/#checklist), like the one CI makes.
* Uploading the exact same file again does nothing and is not an error, so a CI job can be run again.

The file is checked on your computer first, with the rules of [`install`](games.md#checks-before-uploading) and of the platform: built for the ChiliChip console, with metadata, not damaged, not a `launcher`, and at most 8 MB. The API version is printed but not compared: players whose loader is older see "Needs a system update".

## See the review

```console
$ chilichip builds --game 12
    3  v1.1.0                 58 KB  waiting for review
    2  v1.0.1                 57 KB  approved            live on public and testing
    1  v1.0.0                 57 KB  rejected
       Reviewer: Crashes when you press MENU on the title screen.
```

The platform also mails you when a build is approved or rejected.

## Test it, then go live

```bash
chilichip set-live 3 --game 12
```

This puts an approved build on **testing**: you and the testers you named get it on your consoles, everyone else keeps the public build. A build that still waits for review can't go live on any branch.

**Public**, the build all players get, is set only on the game's page on the website.

## From CI

The [game template](https://github.com/chili-chip/game-template#publish-from-ci) has a job that uploads the `.blit` when you publish a GitHub release. In your own workflow, keep the token in a secret and pass it only to the step that uploads:

```yaml
- run: chilichip publish build/game.blit --game 12 --note "$NOTE"
  env:
    CHILI_PLATFORM_TOKEN: ${{ secrets.CHILI_PLATFORM_TOKEN }}
    NOTE: ${{ github.event.release.name }}
```

Pass text like release names through `env`, not straight into `run`, as GitHub's [secure use reference](https://docs.github.com/en/actions/reference/security/secure-use) says.

## Errors

| Message | Cause | Fix |
| ------- | ----- | --- |
| `No upload token.` | `CHILI_PLATFORM_TOKEN` is empty or not set. In CI: the secret is missing. | [Make a token](#before-the-first-upload) |
| `This is not an upload token` | the variable holds something else; it was not sent | copy the token that starts with `chu_` |
| `The platform does not know this upload token` | the token was revoked or copied wrong | make a new one |
| `This token does not work for game 12.` | wrong id, or the token belongs to another game | check the number in the game's address |
| `A reviewer rejected this exact file` | the same file was reviewed before | fix the game and build it again |
| `A game keeps 20 builds.` | the platform keeps up to 20 builds of a game | delete old ones on the game's page |
