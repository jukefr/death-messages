# AGENTS.md

Instructions for future agents working on this repository.

## Project overview

Death Messages (`death-messages`) is a **server-side only** mod for **Fabric and NeoForge** that
replaces the vanilla death message with configurable ones and adds configurable join, leave,
kill-mob, and kill-player actions.

- Display/project name: Death Messages
- Internal Fabric mod id: `death-messages`; internal NeoForge mod id: `death_messages`
  (NeoForge ids cannot contain `-`)
- Fabric and NeoForge main class: `fr.juke.DeathMessages`
- Config file: `config/death-messages.json` (same file on both loaders)
- GitHub: https://github.com/jukefr/death-messages
- Modrinth: https://modrinth.com/mod/death-messages
  (project id `ApuOy844`, slug `death-messages`, license GPL-3.0)
- Package root: `fr.juke`

The project was rebuilt from the old "Fabric Death Messages" Modrinth page. The old source repo
(`jukefr/fabric-death-messages`) is gone. Do not try to restore it; this repository is the source
of truth.

## How this repository is built

This repository uses the workspace's Gradle matrix, copied in shape from
`~/Projects/Grindset/templates/minecraft-mod`. **One Gradle invocation builds one installable JAR per
row**, and a row is one exact Minecraft release on one loader. There is no branch per version any
more: every row lives in `gradle/targets.properties` and shares the same source tree.

The old `1.21.1`, `1.21.11`, `26.1.2`, `neoforge-1.21.1`, `neoforge-1.21.11`, `neoforge-26.1.2` and
`neoforge-26.3` branches stay in git history as the record of how each port was tested. Do not
resurrect them, do not backport to them, and do not add a branch for a new version. A new version is
a new row.

## The most important rule

**Do not change the config keys or their meaning without a migration.**

Current config is version 1:

```json
{
  "configVersion": 1,
  "enabled": true,
  "death": {
    "broadcast_to_everyone": true,
    "default_no_entity": "",
    "default_yes_entity": "",
    "no_entity": {},
    "yes_entity": {}
  },
  "join": { "actions": [], "broadcast_to_everyone": true },
  "leave": { "actions": [], "broadcast_to_everyone": true },
  "kill_entity": { "actions": [], "broadcast_to_everyone": true },
  "kill_player": { "actions": [], "broadcast_to_everyone": true }
}
```

Invariants:

- `death.no_entity` is keyed by **damage type id** (`minecraft:fall`).
- `death.yes_entity` is keyed by **entity type id** (`minecraft:zombie`, `mymod:my_monster`).
- An empty string means **use the vanilla death message**. Do not treat empty as disabled.
- `death.default_no_entity` / `death.default_yes_entity` are fallbacks when no keyed entry matched.
- `join`, `leave`, `kill_entity`, and `kill_player` contain a list of actions. An action starting
  with `/` is a command run by the server console; anything else is a chat message.
- `broadcast_to_everyone` is per-section.
- Placeholders are `${player}`, `${killedEntity}`, `${killedPlayer}`, `${damageType}`.

If a schema change is ever required, bump `configVersion`, keep the old keys readable, and add a
migration path in `DeathMessagesConfig.sanitize()`.

## Invariants of the build

1. **One row, one installable JAR.** Every row in `gradle/targets.properties` builds exactly one
   non-sources JAR, and a row passes only after a matching dedicated server starts, logs
   `Loaded death-messages` and stops with exit code 0. Do not add a row to make the support table
   look better.
2. **Mod IDs are permanent.** Fabric `death-messages`, NeoForge `death_messages`, artifact prefixes
   `death-messages-fabric` and `death-messages-neoforge`, package `fr.juke`, config file
   `death-messages.json`. Changing an id orphans worlds, configs and Modrinth versions.
3. **Gradle runs on JDK 25.** Loom 1.19.4 needs JDK 25 even for rows that compile to Java 21. The
   wrapper is Gradle 9.8.2. A row's `java` field controls its toolchain and `options.release`, not
   the JVM that runs Gradle.
4. **Fabric 1.21.x is remapped, 26.x is not.** 1.21.x rows use `net.fabricmc.fabric-loom-remap`,
   `loom.officialMojangMappings()`, `modImplementation` and a remapped JAR. 26.x rows use
   `net.fabricmc.fabric-loom`, no `mappings` line, plain `implementation` and an unobfuscated JAR.
   Do not mix the two.
5. **NeoForge metadata has two eras.** 1.21.x rows keep `modLoader="javafml"` and
   `loaderVersion="[1,)"` plus `logoFile=`. 26.x rows omit the loader header and use `iconFile=`.
   Both carry the mod's own `[[mixins]]` entry, the icon path and `side="BOTH"` dependencies.
   The file is always `META-INF/neoforge.mods.toml`.
6. **The mod is server-side only.** Fabric metadata uses `"environment": "server"` and a `main`
   entrypoint. Do not add a client entrypoint, a client source set or a client-only dependency.
7. **Builds stay local.** No GitHub Actions, no Dependabot, no hosted CI, ever. Never push, tag or
   publish without the boss agreeing in the moment.

## Rows

`gradle/targets.properties` is the matrix. Each row has `loader`, `minecraft`, `java`, the loader
pins, and `minecraftRange` (the compatibility string written into the JAR's metadata).

| Row | Loader | Minecraft | Java | Loader pin | Jar |
|---|---|---|---|---|---|
| `fabric-1_21_1` | Fabric | 1.21.1 | 21 | loader 0.20.1, API 0.116.18+1.21.1 | `death-messages-fabric-<ver>+mc1.21.1.jar` |
| `fabric-1_21_11` | Fabric | 1.21.11 | 21 | loader 0.20.1, API 0.141.6+1.21.11 | `death-messages-fabric-<ver>+mc1.21.11.jar` |
| `fabric-26_1_2` | Fabric | 26.1.2 | 25 | loader 0.20.1, API 0.155.3+26.1.2 | `death-messages-fabric-<ver>+mc26.1.2.jar` |
| `fabric-26_3` | Fabric | 26.3 | 25 | loader 0.20.1, API 0.166.2+26.3 | `death-messages-fabric-<ver>+mc26.3.jar` |
| `neoforge-1_21_1` | NeoForge | 1.21.1 | 21 | NeoForge 21.1.268 | `death-messages-neoforge-<ver>+mc1.21.1.jar` |
| `neoforge-1_21_11` | NeoForge | 1.21.11 | 21 | NeoForge 21.11.48 | `death-messages-neoforge-<ver>+mc1.21.11.jar` |
| `neoforge-26_1_2` | NeoForge | 26.1.2 | 25 | NeoForge 26.1.2.130 | `death-messages-neoforge-<ver>+mc26.1.2.jar` |
| `neoforge-26_3` | NeoForge | 26.3 | 25 | NeoForge 26.3.0.118 | `death-messages-neoforge-<ver>+mc26.3.jar` |

Why these eight, and not more. Statistics checked in November 2026: `mc-servers.com` 26.3 36.2%,
26.2 20.4%, 1.21.11 13.8%, 26.1.2 4.9%, 1.21.1 4.7%, 1.20.1 3.4%; bStats (2 Nov 2026, 191,920
servers) 26.3 28.4%, 1.21.11 21.8%, 26.2 20.0%, 26.1.2 6.5%, 1.21.4 3.4%. The eight rows cover
roughly 80% of servers. Fabric's technical minimum is 1.16.5 and NeoForge's is 1.20.1, but those
versions are a few percent of servers; do not add a row for them without demand and a tested port.

The `26.2` releases are covered by the `fabric-26_3` and `neoforge-26_3` rows, whose
`minecraftRange` is `>=26.2 <26.4` / `[26.2,26.4)`. There is no separate 26.2 row because the JAR
that was tested for 26.3 is the same JAR that serves 26.2.

## Repository layout

```text
build.gradle                          aggregate build; parses the matrix, wires clean/build
settings.gradle                       includes :fabric:<row> and :neoforge:<row>
gradle/targets.properties             the matrix, one row per exact release and loader
gradle.properties                     identity, version, group, description
fabric/build.gradle                   configures one child project per Fabric row
common/src/main/java/fr/juke/        code both loaders share byte for byte
common/src/compat/<era>/java/        one era shim: PermissionUtil, ResourceIds
common/src/main/resources/           death-messages.mixins.json, assets/death-messages/icon.png
fabric/src/main/java/fr/juke/         the Fabric entrypoint and util/Paths
fabric/src/main/resources/            fabric.mod.json
fabric/targets/<row>/                 child project directory, contains .gitkeep
neoforge/build.gradle                 configures one child project per NeoForge row
neoforge/src/main/java/fr/juke/       the NeoForge entrypoint and util/Paths
neoforge/src/main/resources/META-INF/ neoforge.mods.toml template
neoforge/targets/<row>/               child project directory, contains .gitkeep
scripts/smoke-all.py                  installs and smoke-tests every row
resources/icon.png                    repo/Modrinth icon (not in the JAR)
LICENSE                               GPL-3.0, packed into every JAR
```

The child project directories are separate because Loom and ModDevGradle hold one Minecraft
dependency per project. Every child project's source set is one flat list of directories:
`common/src/main` → `<loader>/src/main` → `common/src/compat/<era>` → `<loader>/src/targets/<row>`,
plus any variant root the row names with `sources=<path>`. Nothing in that list shadows anything —
javac compiles them as one set, so two files declaring the same class is `error: duplicate class`,
not an override. That matters whenever a file has to differ for a group of rows no era covers: give
each variant its own root and name it on the row, never put two variants in one directory. Anything
identical in both loaders belongs in `common/`; a second copy of a shared file is a bug in the
layout, not a per-loader difference.

## Where each difference lives

The code is shared except for four small files. If a change forces a fork of anything else, move the
difference behind a platform helper instead.

| Difference | File |
|---|---|
| Loader entrypoint (`ModInitializer` vs `@Mod`) | `fabric/src/main/java/fr/juke/DeathMessages.java`, `neoforge/src/main/java/fr/juke/DeathMessages.java` |
| Config directory lookup | `fabric/src/main/java/fr/juke/util/Paths.java`, `neoforge/src/main/java/fr/juke/util/Paths.java` |
| `CommandSourceStack` permission check | `common/src/compat/<era>/java/fr/juke/util/PermissionUtil.java`: `source.hasPermission(2)` in era `1_21_1`, `source.permissions().hasPermission(Permissions.COMMANDS_GAMEMASTER)` in era `1_21_11_plus` |
| `ResourceKey` accessor | `common/src/compat/<era>/java/fr/juke/util/ResourceIds.java`: `key.location()` in era `1_21_1`, `key.identifier()` in era `1_21_11_plus` |
| Loader metadata | `fabric/src/main/resources/fabric.mod.json`, `neoforge/src/main/resources/META-INF/neoforge.mods.toml` (templates with `expand`) |
| Mixin level | `death-messages.mixins.json`, expanded per row: `JAVA_21` on 1.21.x, `JAVA_25` on 26.x |
| Minecraft/loader pins | `gradle/targets.properties` |

Those two `util` classes are era shims rather than shared files on purpose: the 1.21.1 API does not
have the methods the modern one added, so one copy cannot compile against both. Rows pick an era
with the `compat` field in `gradle/targets.properties`; adding a version that changes one of those
two calls means adding an era, not editing shared code.

### Platform/version differences

- **1.21.11 and 26.x** renamed `ResourceKey#location()` to `ResourceKey#identifier()`.
  Use `fr.juke.util.ResourceIds.of(key)`; do not call either directly in shared code.
- **1.21.11 and 26.x** removed `CommandSourceStack#hasPermission(int)`. Use
  `fr.juke.util.PermissionUtil.isOperator(source)`.
- **1.21.11 and 26.x** removed `Entity#getServer()`. Use `entity.level().getServer()`, which works
  on every row.
- **1.21.11 and 26.x** use `Identifier` where 1.21.1 used `ResourceLocation`. Use `var` for
  registry keys.
- Fabric uses `ServerPlayConnectionEvents.JOIN`/`DISCONNECT` and
  `ServerLivingEntityEvents.AFTER_DEATH`. NeoForge uses `PlayerEvent.PlayerLoggedInEvent`,
  `PlayerEvent.PlayerLoggedOutEvent` and `LivingEvent.LivingDeathEvent`.
- NeoForge uses `FMLPaths.CONFIGDIR.get()` in `Paths`; Fabric uses
  `FabricLoader.getInstance().getConfigDirectory().toPath()`.
- NeoForge mod id is `death_messages`; the config file name stays `death-messages.json`.

### How the death-message replacement works

1. `DamageSourceMixin` injects at the head of `DamageSource#getLocalizedDeathMessage`.
2. `DeathMessageService.buildDeathMessage` returns `null` (keep vanilla) or a `Component`
   (replace vanilla), and sets a thread-local flag when it replaces the message.
3. `ServerPlayerMixin` clears that flag at the head of `ServerPlayer#die`, then redirects the
   three death-message broadcast calls. If the flag is set, it sends the custom message according
   to `death.broadcast_to_everyone`; otherwise it calls the original method so vanilla team
   visibility is preserved.

Do not replace this with an "after death" event that only adds a second message: that would leave
the vanilla message in place.

## Building

```bash
JAVA_HOME=/usr/lib/jvm/java-25-openjdk \
PATH=/usr/lib/jvm/java-25-openjdk/bin:$PATH \
./gradlew build
```

`./gradlew build` builds all eight rows and is the gate. One row:

```bash
./gradlew :fabric:fabric-26_3:build
./gradlew :neoforge:neoforge-1_21_1:build
```

The installable JAR is the plain JAR in `<loader>/targets/<row>/build/libs`. The `-sources.jar` is
not installable. Fabric rows build a sources JAR; NeoForge rows do not, same as the boilerplate.

## Toolchains

| Row range | Gradle JVM | Loom / plugin | Java target | Mixin level |
|---|---|---|---|---|
| Fabric 1.21.x | 25 | Loom 1.19.4 remap, Mojang mappings | 21 | `JAVA_21` |
| Fabric 26.x | 25 | Loom 1.19.4, no mappings | 25 | `JAVA_25` |
| NeoForge 1.21.x | 25 | ModDevGradle 2.0.148 | 21 | `JAVA_21` |
| NeoForge 26.x | 25 | ModDevGradle 2.0.148 | 25 | `JAVA_25` |

JDK 21 and JDK 25 are installed under `/usr/lib/jvm/`. Gradle itself always runs on 25; the
toolchain resolves 21 for the rows that compile to it. NeoForge rows decompile and patch Minecraft
on the first build of a version, which is slow; later builds use the NeoFormRuntime cache.

Do not lower a mixin level without testing: Mixin rejects class files newer than the configured
level.

## Testing

`scripts/smoke-all.py` installs every row in a temporary directory, starts a real dedicated server,
waits for `Loaded death-messages` and the vanilla `Done (` readiness line, sends `stop` and requires
exit code 0 plus the world-save lines. It needs Python 3 and network access on the first run:

```bash
python3 scripts/smoke-all.py                                   # every row
python3 scripts/smoke-all.py fabric-26_3 neoforge-26_3         # named rows
python3 scripts/smoke-all.py --port 25700 --work-dir /tmp/dm   # overrides
```

It reports `evidence=mod-line` when the mod logged its own line, and
`evidence=vanilla-ready-only` when the row's log carried no mod line — a row is only "verified" in
a report when it says `mod-line`.

A leftover server from an earlier run holds the port and fails the next row; the script refuses to
start when the port is already bound, so pass a different `--port`.

Manual equivalent, per row:

```bash
mkdir -p run
printf 'eula=true\n' > run/eula.txt
printf 'online-mode=false\nserver-port=25700\nwhite-list=false\nnetwork-compression-threshold=-1\nlevel-type=flat\n' > run/server.properties
JAVA_HOME=/usr/lib/jvm/java-25-openjdk \
PATH=/usr/lib/jvm/java-25-openjdk/bin:$PATH \
./gradlew runServer --no-daemon
```

Check the log for:

```text
Created default config with <N> entity types and <N> damage types
Loaded death-messages (<N> entity entries, <N> damage entries)
```

`config/death-messages.json` should contain every entity type for the running version. Mixins are
only applied when their target classes load.

Test at least:

- a config with a custom `yes_entity` message for a common mob;
- a config with an empty entry (vanilla fallback);
- `broadcast_to_everyone` true and false;
- join and leave actions;
- a command action (`/say ...`);
- `/deathmessages reload`.

Do not use `runServer` as release proof: it runs the development classpath, not the installable JAR
with its declared dependencies.

## Git workflow

1. Make the change on a branch off `main`.
2. Build every row: `./gradlew build`.
3. Smoke-test the rows the change touches.
4. Bump `mod_version` in `gradle.properties` when releasing.
5. Run the full `./gradlew build` again, then hand the diff and the test output to the boss.

Nothing is pushed, tagged or published without an explicit instruction in the moment.

## Release

A release is one version, one commit, one tag:

```bash
JAVA_HOME=/usr/lib/jvm/java-25-openjdk ./gradlew clean build      # eight jars
python3 scripts/smoke-all.py --work-dir ~/.cache/mod-smoke/rel    # eight rows green
gh release create <version> --target main --title <version> \
    --notes-file <notes> */targets/*/build/libs/*.jar             # skip *-sources.jar
```

One GitHub release per version carries all eight jars. On Modrinth the same eight jars become
eight versions, because a Modrinth version is one file for one loader on one game version — the
matrix does not reduce that count, it just makes them all come from one commit. List the **exact**
game versions that `scripts/smoke-all.py` actually launched, never the range the jar declares: a
jar that claims `>=26.2 <26.4` was only proven on 26.3. Fabric versions declare
`fabric-api` (`P7dR8mSH`) as a required dependency; NeoForge versions need none.

Versions already published stay listed. Archive a version only when it is genuinely broken, never
because a newer one exists — someone on an older Minecraft still needs the jar that matches it.

Everything outward — `git push`, `gh release`, a Modrinth upload — needs the boss's go-ahead in
the moment. Builds, tests and commits are local and free.

## Modrinth

- Project id: `ApuOy844`
- Project slug: `death-messages` (do not change)
- Title: `Death Messages`
- Environment: `server_only`
- License: GPL-3.0
- Project body mirrors `README.md`
- Loaders: `["fabric"]` or `["neoforge"]`
- Use exact game versions for NeoForge; list every supported game version in Modrinth's
  `game_versions`.

The token lives in `.env` (`MODRINTH_TOKEN=...`), must stay `chmod 600`, and must never be
printed, committed, or pasted into logs.

Load it without echoing it:

```bash
set -a
. ./.env
set +a
```

### Create a version

`POST https://api.modrinth.com/v2/version` is a multipart request:

- `data`: JSON metadata
- one or more file fields listed in `file_parts`
- `Authorization: <token>` header
- a descriptive `User-Agent`

Example:

```bash
UA="jukefr/death-messages-publisher/1.0 (code@juke.fr)"
DATA='{
  "project_id": "ApuOy844",
  "name": "1.1.0 for 26.3",
  "version_number": "1.0.0+26.2",
  "changelog": "First release: custom death messages for every creature, join/leave/kill messages, and Fabric + NeoForge support.",
  "game_versions": ["26.2", "26.3"],
  "version_type": "release",
  "loaders": ["fabric"],
  "environment": "server_only",
  "featured": false,
  "status": "listed",
  "file_parts": ["file"],
  "primary_file": "file",
  "dependencies": []
}'

curl -X POST "https://api.modrinth.com/v2/version" \
  -A "$UA" \
  -H "Authorization: $MODRINTH_TOKEN" \
  -F "data=$DATA;type=application/json" \
  -F "file=@death-messages-fabric-1.1.0+mc26.3.jar;type=application/java-archive"
```

Rules:

- `version_number` must be unique per project. Use `<modversion>+<mcversion>` for Fabric and
  `<modversion>+<mcversion>-neoforge` for NeoForge.
- Each version lists every supported game version in `game_versions`. NeoForge versions use exact
  game versions, not ranges.
- `loaders` is `["fabric"]` for Fabric and `["neoforge"]` for NeoForge.
- `environment` is `server_only`.
- `version_type` is `release`.
- Do not publish alpha/beta/snapshot Minecraft versions.

### Update the project page

When the README changes, update the Modrinth project body with
`PATCH /v2/project/ApuOy844` and a JSON field named `body`. Keep the slug. Also update the source
URL to `https://github.com/jukefr/death-messages`.

### Archive superseded versions

After publishing a new release series, archive every Modrinth version older than the new series.
Do **not** delete them: archived versions remain downloadable by direct link. Archiving needs the
`VERSION_WRITE` scope.

```bash
curl -X PATCH "https://api.modrinth.com/v2/version/<version-id>" \
  -A "jukefr/death-messages-publisher/1.0 (code@juke.fr)" \
  -H "Authorization: $MODRINTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"archived"}'
```

A successful request returns `204 No Content`.

The old 1.0.0 Fabric version from 2021 (`u4m1cYOg`) must be archived after the new series is
published. Its files can stay downloadable.

## Release checklist

1. Confirm every row in `gradle/targets.properties` is intentional and no row is untested.
2. Bump `mod_version` in `gradle.properties`.
3. Build all rows with JDK 25 and confirm one non-sources JAR per row.
4. Smoke-test every row with `python3 scripts/smoke-all.py`, or record which rows were skipped and
   why. Never claim a row was verified when only `evidence=vanilla-ready-only` was seen.
5. Verify the JAR metadata:
   ```bash
   unzip -p fabric/targets/fabric-26_3/build/libs/<jar> fabric.mod.json
   unzip -p neoforge/targets/neoforge-1_21_1/build/libs/<jar> META-INF/neoforge.mods.toml
   ```
   Check the Fabric id/entrypoint/environment/minecraft range/java, and the NeoForge modId, mixin
   entry, icon and side; the 1.21.x TOML keeps `modLoader="javafml"` + `loaderVersion="[1,)"`, the
   26.x TOML does not.
6. Ask before pushing, tagging or publishing. Then: commit, push, grouped tags per release series,
   GitHub release with both loaders' JARs, one Modrinth version per loader.
7. Archive every Modrinth version older than the new series.

## Common pitfalls

- **Empty string means vanilla.** Do not skip empty entries when looking up a message; treat them
  as "no custom message" and fall through to the default template.
- **Entity vs damage key.** A zombie hit uses `yes_entity` (`minecraft:zombie`), not
  `no_entity` (`minecraft:mob_attack`). Falling uses `no_entity` (`minecraft:fall`).
- **Projectiles.** Use `source.getEntity()` first (the shooter), then `source.getDirectEntity()`
  (the arrow). This is why a skeleton's arrow says "slain by a skeleton".
- **`Entity#getServer()` is gone in 1.21.11+.** Use `level().getServer()`.
- **`ResourceKey#location()` is gone in 1.21.11+.** Use `ResourceIds.of`.
- **`hasPermission(int)` is gone in 1.21.11+.** Use `PermissionUtil.isOperator`.
- **Duplicate class.** `PermissionUtil` and `ResourceIds` live only in
  `common/src/compat/<era>/java`, never in `src/main` and never in a row overlay.
- **Mixin levels.** 1.21.x uses `JAVA_21`; 26.x uses `JAVA_25`.
- **NeoForge mod id** is `death_messages`, not `death-messages`.
- **NeoForge mixins** must be registered in `neoforge.mods.toml` with `[[mixins]]`.
- **NeoForge icon attribute.** `logoFile` on 1.21.x, `iconFile` on 26.x.
- **Wrong Gradle JVM.** Loom 1.19.4 needs JDK 25 to run Gradle, even for Java 21 targets.
- **26.x mappings** — no Yarn, no `mappings` line, plain `implementation`, not `modImplementation`.
- **Config reload** — `/deathmessages reload` is operator-only.
- **`expand` and `$`.** Metadata templates use Gradle `expand`; a `$` in a display name or
  description breaks `processResources`.
- **`.env` and `run*/`** — both are gitignored. Keep them out of commits.
- **No internal names.** `Grindset`, `GrindApp`, `GrindCraft` and `com.grindcraft` never appear in
  this repository, its metadata or its JARs.
