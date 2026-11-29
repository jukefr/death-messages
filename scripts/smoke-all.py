#!/usr/bin/env python3
"""Install and smoke-test every JAR in gradle/targets.properties.

The test installs the real loader, puts the mod JAR and its declared Fabric API
dependency in mods/, starts a dedicated server, waits for the mod line and
readiness, sends stop, and requires a clean exit.

The mod's readiness line is "Loaded death-messages (...)" from its entrypoint.
If a loader's log carries no mod line at all, the script falls back to the
vanilla "Done (" line and says so in the result, so a row is never reported as
verified by the mod line when it was not.
"""

import argparse
import json
import os
import re
import select
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JAVA = {
    21: "/usr/lib/jvm/java-21-openjdk",
    25: "/usr/lib/jvm/java-25-openjdk",
}
MOD_READY = "Loaded death-messages"
VANILLA_READY = "Done ("
FABRIC_INSTALLER_URL = "https://meta.fabricmc.net/v2/versions/installer"


def load_properties(path):
    values = {}
    with open(path) as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            values[key] = value
    return values


def load_targets():
    values = load_properties(ROOT / "gradle/targets.properties")
    targets = []
    for target_id in values["targets"].split(","):
        target_id = target_id.strip()
        if not target_id:
            continue
        target = {"id": target_id}
        for field in ("loader", "minecraft", "java", "loaderVersion", "apiVersion", "neoVersion"):
            target[field] = values.get(f"{target_id}.{field}")
        targets.append(target)
    return targets


def java_env(java_home):
    env = os.environ.copy()
    env["JAVA_HOME"] = java_home
    env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env["PATH"]
    return env


def download(url, destination):
    destination = Path(destination)
    if destination.exists():
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {url}", flush=True)
    with urllib.request.urlopen(url, timeout=120) as response, open(destination, "wb") as handle:
        shutil.copyfileobj(response, handle)
    return destination


def run_install(command, env, log):
    log = Path(log)
    with open(log, "ab") as handle:
        return subprocess.run(
            command, env=env, cwd=log.parent,
            stdout=handle, stderr=subprocess.STDOUT, timeout=900,
        ).returncode


def fabric_installer(cache):
    if not (cache / "fabric-installer.jar").exists():
        with urllib.request.urlopen(FABRIC_INSTALLER_URL, timeout=60) as response:
            versions = json.load(response)
        url = next(item["url"] for item in versions if item.get("stable"))
        download(url, cache / "fabric-installer.jar")
    return cache / "fabric-installer.jar"


def fabric_api_jar(cache, version):
    filename = f"fabric-api-{version}.jar"
    return download(
        f"https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/{version}/{filename}",
        cache / filename,
    )


def install_fabric(target, directory, env, cache):
    launch = directory / "fabric-server-launch.jar"
    if not launch.exists():
        log = cache / f"{target['id']}-install.log"
        command = [
            "java", "-jar", str(fabric_installer(cache)), "server",
            "-dir", str(directory),
            "-mcversion", target["minecraft"],
            "-loader", target["loaderVersion"],
            "-downloadMinecraft",
        ]
        code = run_install(command, env, log)
        if code != 0:
            raise RuntimeError(f"Fabric installer failed with {code}; see {log}")
    mods = directory / "mods"
    mods.mkdir(exist_ok=True)
    for old in mods.glob("*.jar"):
        old.unlink()
    shutil.copy(jar_path(target), mods)
    shutil.copy(fabric_api_jar(cache, target["apiVersion"]), mods)
    return ["java", "-Xmx2G", "-jar", "fabric-server-launch.jar", "nogui"]


def install_neoforge(target, directory, env, cache):
    installer = directory / "installer.jar"
    if not installer.exists():
        url = (
            "https://maven.neoforged.net/releases/net/neoforged/neoforge/"
            f"{target['neoVersion']}/neoforge-{target['neoVersion']}-installer.jar"
        )
        download(url, installer)
    if not (directory / "run.sh").exists():
        log = cache / f"{target['id']}-install.log"
        code = run_install(["java", "-jar", str(installer), "--installServer", str(directory)], env, log)
        if code != 0:
            raise RuntimeError(f"NeoForge installer failed with {code}; see {log}")
    mods = directory / "mods"
    mods.mkdir(exist_ok=True)
    for old in mods.glob("*.jar"):
        old.unlink()
    shutil.copy(jar_path(target), mods)
    (directory / "user_jvm_args.txt").write_text("-Xmx2G\n")
    return ["sh", "run.sh", "nogui"]


def jar_path(target):
    properties = load_properties(ROOT / "gradle.properties")
    artifact = properties["mod_artifact"]
    version = properties["mod_version"]
    loader = target["loader"]
    path = (
        ROOT / loader / "targets" / target["id"] / "build" / "libs"
        / f"{artifact}-{loader}-{version}+mc{target['minecraft']}.jar"
    )
    if not path.exists():
        raise RuntimeError(f"missing {path}; run ./gradlew clean build first")
    return path


def port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def run_server(target, directory, command, env, port, timeout):
    if not port_free(port):
        raise RuntimeError(
            f"port {port} is already in use; pick another one with --port "
            f"(a leftover server from an earlier run will fail every row)"
        )
    process = subprocess.Popen(
        command, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        stdin=subprocess.PIPE, text=True, bufsize=1, env=env,
        start_new_session=True,
    )
    started = time.time()
    ready = loaded = stopping = saved = stopped = False
    lines = []
    while time.time() - started < timeout:
        readable, _, _ = select.select([process.stdout], [], [], 1)
        if readable:
            line = process.stdout.readline()
            if not line:
                break
            clean = re.sub(r"\x1b\[[0-9;]*m", "", line)
            lines.append(clean)
            if VANILLA_READY in clean:
                ready = True
            if MOD_READY in clean:
                loaded = True
            if "Stopping server" in clean:
                stopping = True
            if "All dimensions are saved" in clean or "Saving worlds" in clean:
                saved = True
            if ready and not stopped:
                process.stdin.write("stop\n")
                process.stdin.flush()
                stopped = True
        if process.poll() is not None:
            break
    if process.poll() is None and stopped:
        try:
            process.stdin.write("stop\n")
            process.stdin.flush()
        except (BrokenPipeError, ValueError):
            pass
        try:
            process.wait(timeout=90)
        except subprocess.TimeoutExpired:
            pass
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if process.poll() is not None:
            break
        try:
            os.killpg(os.getpgid(process.pid), sig)
        except ProcessLookupError:
            break
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            continue
    for stream in (process.stdin, process.stdout):
        if stream is not None:
            try:
                stream.close()
            except (BrokenPipeError, ValueError):
                pass
    evidence = "mod-line" if loaded else "vanilla-ready-only"
    ok = ready and stopping and saved and process.returncode == 0
    return ok, loaded, evidence, lines, process.returncode


def write_server_files(directory, port):
    (directory / "eula.txt").write_text("eula=true\n")
    (directory / "server.properties").write_text(
        "online-mode=false\n"
        f"server-port={port}\n"
        "server-ip=127.0.0.1\n"
        "white-list=false\n"
        "max-players=2\n"
        "motd=Death Messages smoke test\n"
        "level-type=flat\n"
        "level-name=world\n"
        "view-distance=4\n"
        "simulation-distance=4\n"
        "sync-chunk-writes=false\n"
        "enable-command-block=false\n"
        "spawn-protection=0\n"
        "network-compression-threshold=-1\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("only", nargs="*", help="target ids to test; default is every row")
    parser.add_argument("--work-dir", default="/tmp/death-messages-smoke")
    parser.add_argument("--java-21", default=DEFAULT_JAVA[21])
    parser.add_argument("--java-25", default=DEFAULT_JAVA[25])
    parser.add_argument("--port", type=int, default=25600)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()

    java_homes = {21: args.java_21, 25: args.java_25}
    for version, home in java_homes.items():
        if not Path(home, "bin", "java").exists():
            parser.error(f"Java {version} not found at {home}")

    work = Path(args.work_dir)
    cache = work / "_cache"
    cache.mkdir(parents=True, exist_ok=True)

    selected = set(args.only)
    failures = 0
    for target in load_targets():
        if selected and target["id"] not in selected:
            continue
        directory = work / target["id"]
        directory.mkdir(parents=True, exist_ok=True)
        env = java_env(java_homes[int(target["java"])])
        print(f"=== {target['id']} ({target['loader']} {target['minecraft']})", flush=True)
        if target["loader"] == "fabric":
            command = install_fabric(target, directory, env, cache)
        else:
            command = install_neoforge(target, directory, env, cache)
        write_server_files(directory, args.port)
        ok, loaded, evidence, lines, code = run_server(
            target, directory, command, env, args.port, args.timeout
        )
        log = cache / f"{target['id']}-run.log"
        log.write_text("".join(lines))
        print(
            f"=== {target['id']}: {'PASS' if ok else 'FAIL'} exit={code} "
            f"evidence={evidence} log={log}",
            flush=True,
        )
        if not loaded:
            print(
                f"=== {target['id']}: warning: no '{MOD_READY}' line; "
                f"accepted the vanilla '{VANILLA_READY}' readiness line only",
                flush=True,
            )
        if not ok:
            failures += 1
            for line in lines[-40:]:
                print(line, end="")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
