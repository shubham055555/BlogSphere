#!/usr/bin/env python3
"""Promote a tested Jenkins image to the Kubernetes Green preview."""

import os
import re
import subprocess
import sys
from pathlib import Path


def run(*args):
    subprocess.run(args, check=True)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


# Identify the exact backend source used by this Jenkins build.
source_tree = output("git", "rev-parse", "HEAD:backend")

# Always compare against the latest GitHub main branch.
run("git", "fetch", "--no-tags", "origin", "main")
remote_tree = output("git", "rev-parse", "origin/main:backend")

if source_tree != remote_tree:
    print("SKIPPED: GitHub main has newer backend code.")
    sys.exit(0)

version = f"green-{source_tree[:12]}"
image = f"blogsphere:{version}"

# Work from the latest remote manifest.
run("git", "checkout", "-B", "gitops-promotion", "origin/main")

manifest = Path("kubernetes/green.yaml")
original = manifest.read_text(encoding="utf-8")

updated, image_matches = re.subn(
    r"(?m)^(\s*image:\s*)blogsphere:[^\n]+$",
    lambda match: match.group(1) + image,
    original,
)

updated, version_matches = re.subn(
    r"(?m)^(\s*value:\s*)green-[^\n]+$",
    lambda match: match.group(1) + version,
    updated,
)

if image_matches != 1 or version_matches != 1:
    raise RuntimeError("Unexpected Green manifest format. No push performed.")

if updated == original:
    print(f"SKIPPED: Green preview already uses {version}")
    sys.exit(0)

# Tag the previously tested image in the local Docker engine.
build_number = os.environ["BUILD_NUMBER"]
run("docker", "tag", f"blogsphere:ci-{build_number}", image)

manifest.write_text(updated, encoding="utf-8")

run("git", "config", "user.name", "BlogSphere Jenkins")
run("git", "config", "user.email", "jenkins@blogsphere.local")

run("git", "add", "--", "kubernetes/green.yaml")
run("git", "commit", "-m", f"ci(gitops): promote {version}")

# Fast-forward push only. Never force-push main.
run("git", "push", "origin", "HEAD:main")

print(f"GitOps promotion pushed: {image}")
print("ArgoCD can now synchronize the Green deployment.")
