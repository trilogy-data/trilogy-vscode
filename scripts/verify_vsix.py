"""Check a finished VSIX, then run its server and DuckDB on the target host."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

ELF = {62: "linux-x64", 183: "linux-arm64"}
PE = {0x8664: "win32-x64", 0xAA64: "win32-arm64"}
MACH_O = {0x01000007: "darwin-x64", 0x0100000C: "darwin-arm64"}
DIST = "extension/dist/"
LIBRARY = {"linux": "libduckdb.so", "darwin": "libduckdb.dylib", "win32": "duckdb.dll"}


def binary_targets(path: Path) -> set[str]:
    """Read machine IDs from 64-bit ELF, PE, and thin or universal Mach-O files."""
    with path.open("rb") as binary:
        header = binary.read(64)
        if header.startswith(b"\x7fELF\x02\x01"):
            machine = int.from_bytes(header[18:20], "little")
            return {ELF[machine]}
        if header.startswith(b"MZ"):
            binary.seek(int.from_bytes(header[60:64], "little"))
            if binary.read(4) == b"PE\0\0":
                machine = int.from_bytes(binary.read(2), "little")
                return {PE[machine]}
        if header.startswith(b"\xcf\xfa\xed\xfe"):
            return {MACH_O[int.from_bytes(header[4:8], "little")]}
        if header.startswith(b"\xca\xfe\xba\xbe"):
            # DuckDB ships a universal libduckdb.dylib with 20-byte fat_arch entries.
            binary.seek(8)
            return {
                MACH_O[int.from_bytes(binary.read(20)[:4], "big")]
                for _ in range(int.from_bytes(header[4:8], "big"))
            }
    raise ValueError(f"Unrecognized binary format: {path}")


def verify_package(archive: ZipFile, target: str, root: Path) -> Path:
    manifest = ElementTree.fromstring(archive.read("extension.vsixmanifest"))
    identity = manifest.find("./{*}Metadata/{*}Identity")
    actual = identity.get("TargetPlatform") if identity is not None else None
    if actual != target:
        raise ValueError(f"Expected VSIX target {target}, found {actual}")

    archive.extractall(root)
    dist = root / DIST
    platform = target.split("-")[0]
    server = dist / "trilogy-language-server"
    if platform == "win32":
        server = server.with_suffix(".exe")
    binding = dist / "node_modules" / "@duckdb" / f"node-bindings-{target}"
    module_pattern = "_duckdb.*pyd" if platform == "win32" else "_duckdb.*so"
    python_modules = list((dist / "_internal").glob(module_pattern))
    if not python_modules:
        raise ValueError("Missing Python DuckDB module in packaged server")

    for path in [
        server,
        *python_modules,
        binding / "duckdb.node",
        binding / LIBRARY[platform],
    ]:
        targets = binary_targets(path)
        print(f"{path.relative_to(dist)}: {', '.join(sorted(targets))}", flush=True)
        if target not in targets:
            raise ValueError(
                f"{path.name} targets {sorted(targets)}, expected {target}"
            )

    if platform != "win32":
        # zipfile.extractall does not preserve the executable bit. Check it first.
        mode = archive.getinfo(DIST + server.name).external_attr >> 16
        if not mode & 0o100:
            raise ValueError(f"{server.name} is not executable in the VSIX")
        server.chmod(0o755)
    return server


def smoke_test(server: Path, target: str) -> None:
    subprocess.run(
        [server],
        cwd=server.parent,
        env={**os.environ, "in-ci": "true"},
        check=True,
        timeout=300,
    )
    subprocess.run(
        [
            "node",
            "--no-global-search-paths",
            Path(__file__).with_name("smoke_duckdb.cjs").resolve(),
            target,
        ],
        cwd=server.parent,
        check=True,
        timeout=60,
    )


if __name__ == "__main__":
    _, target, vsix = sys.argv
    with TemporaryDirectory() as tmp, ZipFile(vsix) as archive:
        server = verify_package(archive, target, Path(tmp))
        smoke_test(server, target)
