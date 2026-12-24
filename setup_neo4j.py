"""
Automated Neo4j and Graph Data Science (GDS) Provisioning Script.
Deploys a standalone compatible Neo4j 5.26.0 + GDS 2.13.4 + OpenJDK 21 onto drive E:
without impacting drive C: or other installed software.
"""

import os
import sys
import zipfile
import shutil
import urllib.request
from pathlib import Path

BASE_DIR = Path("E:/Neo4j")
JDK_URL = "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.6%2B7/OpenJDK21U-jdk_x64_windows_hotspot_21.0.6_7.zip"
NEO4J_URL = "https://dist.neo4j.org/neo4j-community-5.26.0-windows.zip"
GDS_URL = "https://github.com/neo4j/graph-data-science/releases/download/2.13.4/neo4j-graph-data-science-2.13.4.jar"

HEADERS = {"User-Agent": "Mozilla/5.0"}


def download_file(url: str, dest_path: Path):
    if dest_path.exists():
        print(f"[OK] Already downloaded: {dest_path.name}")
        return
    print(f"[DOWNLOADING] {url} -> {dest_path}...")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req) as resp, open(dest_path, "wb") as out:
        total = int(resp.headers.get("Content-Length", 0))
        downloaded = 0
        block_size = 1024 * 1024
        while True:
            chunk = resp.read(block_size)
            if not chunk:
                break
            downloaded += len(chunk)
            out.write(chunk)
            if total > 0:
                percent = (downloaded / total) * 100
                print(f"\r  Progress: {downloaded / 1024 / 1024:.1f} MB / {total / 1024 / 1024:.1f} MB ({percent:.1f}%)", end="")
    print(f"\n[DONE] Downloaded: {dest_path.name}")


def extract_zip(zip_path: Path, extract_to: Path):
    print(f"[EXTRACTING] {zip_path.name} to {extract_to}...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_to)
    print(f"[DONE] Extracted {zip_path.name}")


def main():
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    downloads_dir = BASE_DIR / "downloads"
    downloads_dir.mkdir(exist_ok=True)

    # 1. Download components
    jdk_zip = downloads_dir / "jdk21.zip"
    neo4j_zip = downloads_dir / "neo4j-5.26.0.zip"
    gds_jar = downloads_dir / "neo4j-graph-data-science-2.13.4.jar"

    download_file(JDK_URL, jdk_zip)
    download_file(NEO4J_URL, neo4j_zip)
    download_file(GDS_URL, gds_jar)

    # 2. Extract JDK
    jdk_target_dir = BASE_DIR / "jdk21"
    if not (jdk_target_dir / "bin" / "java.exe").exists():
        extract_zip(jdk_zip, BASE_DIR)
        # Find extracted folder (e.g., jdk-21.0.6+7)
        for p in BASE_DIR.iterdir():
            if p.is_dir() and "jdk-21" in p.name:
                if jdk_target_dir.exists():
                    shutil.rmtree(jdk_target_dir)
                p.rename(jdk_target_dir)
                break

    # 3. Extract Neo4j
    neo4j_target_dir = BASE_DIR / "neo4j-5.26.0"
    if not (neo4j_target_dir / "bin" / "neo4j.bat").exists():
        extract_zip(neo4j_zip, BASE_DIR)
        for p in BASE_DIR.iterdir():
            if p.is_dir() and "neo4j-community-5.26" in p.name:
                if neo4j_target_dir.exists():
                    shutil.rmtree(neo4j_target_dir)
                p.rename(neo4j_target_dir)
                break

    # 4. Copy GDS plugin jar
    plugins_dir = neo4j_target_dir / "plugins"
    plugins_dir.mkdir(exist_ok=True)
    dest_gds = plugins_dir / "neo4j-graph-data-science-2.13.4.jar"
    if not dest_gds.exists():
        shutil.copy2(gds_jar, dest_gds)
        print(f"[OK] Installed GDS plugin jar to {dest_gds}")

    # 5. Configure neo4j.conf
    conf_path = neo4j_target_dir / "conf" / "neo4j.conf"
    with open(conf_path, "r", encoding="utf-8") as f:
        conf_content = f.read()

    gds_config = """
# =====================================================================
# Graph Data Science (GDS) Configuration
# =====================================================================
dbms.security.procedures.unrestricted=gds.*
dbms.security.procedures.allowlist=gds.*
server.default_listen_address=0.0.0.0
server.bolt.listen_address=:7687
server.http.listen_address=:7474
"""
    if "dbms.security.procedures.unrestricted=gds.*" not in conf_content:
        with open(conf_path, "a", encoding="utf-8") as f:
            f.write(gds_config)
        print("[OK] Updated neo4j.conf with GDS procedure settings.")

    print("\n[SUCCESS] Neo4j 5.26.0, GDS 2.13.4, and OpenJDK 21 are fully installed on E:\\Neo4j!")


if __name__ == "__main__":
    main()

