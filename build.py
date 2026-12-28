#!/usr/bin/env python3
"""Builds the image, pushes it to a registry, and writes the package to upload, with the digest of that image.

docker login registry.example.com
./build.py registry.example.com/acme/notebook
"""

import argparse
import io
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = re.compile(r"registry\.example\.com/notebook@sha256:0{64}")


def package(image: str) -> bytes:
    """The zip file, with ``plugin.yaml`` at its top."""
    text = PLACEHOLDER.sub(image, (HERE / "package/plugin.yaml").read_text(encoding="utf-8"))
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("plugin.yaml", text)
        for path in sorted((HERE / "package/ui").iterdir()):
            archive.write(path, f"ui/{path.name}")
    return file.getvalue()


def build(repository: str, version: str) -> str:
    """The image, pinned by the digest that the registry has."""
    tag = f"{repository}:{version}"
    arguments = ["--platform", "linux/amd64", "--build-arg", f"VERSION={version}", "--tag", tag]
    docker("build", *arguments, str(HERE / "image"))
    docker("push", tag)
    pushed = docker("inspect", "--format", '{{join .RepoDigests "\\n"}}', tag, capture=True).splitlines()
    name = repository.removeprefix("docker.io/")  # which Docker leaves out
    return next(
        f"docker.io/{digest}" if name != repository else digest
        for digest in pushed
        if digest.startswith(f"{name}@sha256:")
    )


def docker(*arguments: str, capture: bool = False) -> str:
    result = subprocess.run(
        [shutil.which("docker") or "docker", *arguments],
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
    )
    return result.stdout or ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repository", help="where to push the image: the registry and a name in it, without a tag")
    options = parser.parse_args()
    declared = re.search(r"(?m)^version: ([^ #\n]+)", (HERE / "package/plugin.yaml").read_text(encoding="utf-8"))
    if not declared:
        sys.exit("package/plugin.yaml has no version")
    version = declared[1]
    image = build(options.repository, version)
    file = HERE / "dist" / f"notebook-{version}.zip"
    file.parent.mkdir(exist_ok=True)
    file.write_bytes(package(image))
    sys.stdout.write(f"{image}\nUpload {file}\n")


if __name__ == "__main__":
    main()
