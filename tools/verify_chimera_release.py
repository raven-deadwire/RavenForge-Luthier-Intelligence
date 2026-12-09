#!/usr/bin/env python3
"""Fail-closed website release contract. Public reads deliberately use no token.

--offline validates reviewed local content only; it never authorizes publication.
Default mode additionally verifies the public tag, provenance, packages and images.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPO = "raven-deadwire/SpectralForge-Chimera-Amp-Matrix"
API = f"https://api.github.com/repos/{REPO}"
RAW = f"https://raw.githubusercontent.com/{REPO}/"
WEB = f"https://github.com/{REPO}"


class InvalidRelease(Exception):
    pass


def require(condition, message):
    if not condition:
        raise InvalidRelease(message)


def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def fetch(url, method="GET"):
    request = Request(url, method=method, headers={"User-Agent": "RavenForge-public-release-verifier", "Accept": "*/*"})
    with urlopen(request, timeout=40) as response:
        require(response.status == 200, f"Public URL is not HTTP 200: {url}")
        require(urlsplit(response.url).scheme == "https", f"Non-HTTPS redirect: {url}")
        body = b"" if method == "HEAD" else response.read(32 * 1024 * 1024 + 1)
        require(len(body) <= 32 * 1024 * 1024, f"Unexpectedly large document/image: {url}")
        return body, dict(response.headers)


def public_json(url):
    return json.loads(fetch(url)[0].decode("utf-8-sig"))


def load_inventory(root=ROOT):
    run = subprocess.run(["node", str(root / "tools/chimera_page_inventory.cjs")], cwd=root,
                         text=True, capture_output=True, check=True)
    return json.loads(run.stdout)


def product_markup(root):
    page = (root / "index.html").read_bytes()
    match = re.search(rb'<section\b[^>]*\bid="chimera"[^>]*>.*?</section>', page, re.S)
    require(match is not None, "Missing product markup")
    return match.group(0)


def validate_native_preset_observations(lock, rigs):
    capture = rigs["capture_provenance"]
    require(rigs["source_sha"] == capture["source_sha"]
            == capture["compiled_version"]["source_sha"] == lock["source_sha"]
            and rigs["release_version"] == capture["compiled_version"]["version"] == lock["version"]
            and rigs["controller_source_sha"] == capture["controller_source_sha"]
            and rigs["run_url"] == capture["run_url"]
            and capture["product_checkout_clean"] is True
            and capture["capture"]["parameter_overrides"] == [], "Native preset source identity differs")
    observations = capture["capture"]["images"]
    observed = {record["file"]: record for record in observations}
    require(len(observed) == len(observations) == len(rigs["images"])
            and {record["artifact_path"] for record in rigs["images"]} == set(observed),
            "Capture report preset inventory differs")
    for record in rigs["images"]:
        artifact_path = record["artifact_path"]
        require(record["file"] == "assets/chimera/" + artifact_path,
                "Native preset website path differs: " + artifact_path)
        # The website adds only its path prefix and the original artifact path.
        # Preserve every other observed field, including nested amp/timing data.
        original = {key: value for key, value in record.items() if key != "artifact_path"}
        original["file"] = artifact_path
        require(original == observed[artifact_path],
                "Native preset observation differs from capture: " + artifact_path)


def validate_current_native_capture(lock, root=ROOT):
    """Optional current snapshots supplement the unchanged historical capture."""
    if "current_native_capture" not in lock:
        return None
    capture = lock["current_native_capture"]
    path = capture["provenance_file"]
    require(re.fullmatch(r"assets/chimera/[A-Za-z0-9_-]+\.json", path)
            and (root / path).resolve().is_relative_to(root.resolve()), "Unsafe current capture provenance path")
    body = (root / path).read_bytes()
    require(lock["reviewed_files"].get(path) == hashlib.sha256(body).hexdigest(), "Unreviewed current capture provenance")
    proof = json.loads(body)
    require(proof.get("schema") == "spectralforge.chimera.homepage-native-ci-snapshots.v1"
            and proof.get("pixel_edits") is False, "Invalid current capture provenance")
    require(all(proof.get(k) == capture.get(k) == lock[k] for k in ("source_sha", "version"))
            and all(type(capture.get(k)) is type(proof.get(k)) is int and capture[k] > 0 and proof[k] == capture[k]
                    for k in ("run_id", "run_attempt")), "Current capture source/version/run differs")
    require(proof.get("platform") == capture.get("platform") in ("windows", "macos", "linux")
            and proof.get("capture_kind") == capture.get("capture_kind") in
            ("native-peer-component-snapshot", "component-snapshot"), "Current capture kind/platform differs")
    artifacts, images = proof["artifacts"], proof["images"]
    ids = {a["id"] for a in artifacts}
    require(artifacts and images and len(ids) == len(artifacts) == len({a["name"] for a in artifacts})
            and all(type(a["id"]) is int and a["id"] > 0 and a["name"]
                    and type(a.get("run_id", proof["run_id"])) is int and a.get("run_id", proof["run_id"]) > 0
                    and re.fullmatch(r"[0-9a-f]{64}", a["sha256"])
                    and type(a["size_bytes"]) is int and a["size_bytes"] > 0 for a in artifacts),
            "Invalid or duplicate current capture artifacts")
    files, members = set(), set()
    for record in images:
        filename, member, artifact_id = record["file"], record["artifact_path"], record["artifact_id"]
        require(re.fullmatch(r"assets/chimera/[A-Za-z0-9_-]+\.png", filename)
                and re.fullmatch(r"(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.png", member)
                and not {".", ".."}.intersection(member.split("/"))
                and (root / filename).resolve().is_relative_to(root.resolve()), "Unsafe current capture image path")
        require(type(artifact_id) is int and artifact_id in ids and filename not in files
                and (artifact_id, member) not in members, "Duplicate or unbound current capture image")
        files.add(filename)
        members.add((artifact_id, member))
        contents = (root / filename).read_bytes()
        require(record.get("pixel_edits") is False and len(contents) == record["size_bytes"]
                and hashlib.sha256(contents).hexdigest() == record["sha256"]
                == lock["reviewed_files"].get(filename), "Current capture image bytes/edits differ: " + filename)
        require(len(contents) >= 33 and contents[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                and all(type(record[k]) is int and record[k] > 0 for k in ("width", "height"))
                and struct.unpack(">II", contents[16:24]) == (record["width"], record["height"]),
                "Current capture PNG dimensions differ: " + filename)
    require({identity for identity, _ in members} == ids, "Unreferenced current capture artifact")
    return proof


def validate_current_native_capture_public(proof):
    if proof is None:
        return
    for run_id in {proof["run_id"]} | {a.get("run_id", proof["run_id"]) for a in proof["artifacts"]}:
        run = public_json(API + "/actions/runs/" + str(run_id))
        require(run.get("id") == run_id and run.get("run_attempt") == proof["run_attempt"]
                and run.get("head_sha") == proof["source_sha"]
                and run.get("status") == "completed" and run.get("conclusion") == "success",
                "Current capture run has not succeeded for this source/attempt")
    for expected in proof["artifacts"]:
        artifact = public_json(API + "/actions/artifacts/" + str(expected["id"]))
        workflow_run = artifact.get("workflow_run") or {}
        require(artifact.get("id") == expected["id"] and artifact.get("name") == expected["name"]
                and artifact.get("digest") == "sha256:" + expected["sha256"]
                and artifact.get("size_in_bytes") == expected["size_bytes"]
                and workflow_run.get("id") == expected.get("run_id", proof["run_id"])
                and workflow_run.get("head_sha") == proof["source_sha"],
                "Current capture artifact differs from CI archive: " + expected["name"])


def homepage_release(root=ROOT):
    release = json.loads((root / "assets/chimera-homepage-release.json").read_text())
    require(release["tag"] == "v" + release["version"]
            and re.fullmatch(r"[0-9a-f]{40}", release["source_sha"]), "Invalid homepage release pin")
    return release


def validate_homepage_links(target, page):
    base = WEB + "/releases/"
    downloads = base + "download/" + target["tag"] + "/"
    expected = {downloads + n for n in target["assets"]}
    expected.add(base + "tag/" + target["tag"])
    aax = target["aax_test_build"]
    require(aax["tag"] == target["tag"] + "-aax-dev" and aax["source_sha"] == target["source_sha"]
            and len(aax["assets"]) == 2
            and all(name.endswith("-AAX-UNSIGNED-DEVELOPMENT.zip") for name in aax["assets"]),
            "Invalid AAX test build pin")
    expected.update(base + "download/" + aax["tag"] + "/" + n for n in aax["assets"])
    expected.add(base + "tag/" + aax["tag"])
    notes = RAW + target["source_sha"] + "/" + target["notes_path"]
    actual = {item["url"] for item in page["links"]
              if item["url"].startswith((base + "download/", base + "tag/"))}
    require(actual == expected, f"Incorrect homepage release link inventory: {page['file']}")
    notes_asset = target.get("notes_asset")
    if notes_asset is not None:
        require(notes_asset in target["assets"], "Unpinned homepage release notes asset")
        notes = downloads + notes_asset
    require(notes in {item["url"] for item in page["links"]}, "Missing pinned homepage release notes")
    if "expiry_display" in target:
        require(target["expiry_display"][page["lang"]] in page["text"], "Wrong homepage beta expiry")
    require(page.get("releaseVersion") == "OPEN BETA · " + target["tag"], "Wrong homepage display version")
    unsigned = {
        "en": ("AAX test build (unsigned)",
               "an unsigned test build, not a signed release for retail Pro Tools",
               "does not load in ordinary (retail) Pro Tools",
               "no Pro Tools has loaded it yet"),
        "ko": ("AAX 테스트 빌드 (미서명)",
               "서명되지 않은 테스트 빌드이며, 일반판 Pro Tools용 서명 배포가 아닙니다",
               "일반(상용) Pro Tools에서는 열리지 않습니다",
               "아직 어떤 Pro Tools에서도 로드 시험을 하지 않았습니다"),
        "de": ("AAX-Testbuild (unsigniert)",
               "ein unsignierter Testbuild und keine signierte Veröffentlichung für das normale Pro Tools",
               "lädt er nicht im normalen (Retail-)Pro Tools",
               "wurde noch in keinem Pro Tools geladen"),
    }[page["lang"]]
    require(all(phrase in page["text"] for phrase in unsigned[1:]), "Missing localized unsigned AAX notice")
    for item in page["links"]:
        if "/releases/download/" + aax["tag"] + "/" in item["url"]:
            require(item.get("text") == unsigned[0], "AAX test build link is not labelled unsigned")
    # The signed beta itself ships no AAX; only the separate unsigned test release does.
    require(not any("aax" in name.lower() for name in target["assets"]), "AAX cannot be listed for this beta")


def validate_homepage_public(target):
    tag = target["tag"]
    ref = public_json(API + "/git/ref/tags/" + tag)["object"]
    if ref["type"] == "tag":
        ref = public_json(API + "/git/tags/" + ref["sha"])["object"]
    require(ref["type"] == "commit", "Unresolved homepage release tag")
    assets = validate_release_metadata(target, public_json(API + "/releases/tags/" + tag), ref["sha"])
    for name, digest in target["assets"].items():
        require(assets[name]["digest"] == digest, "Homepage asset digest changed: " + name)
    body, _ = fetch(RAW + target["source_sha"] + "/" + target["notes_path"])
    require(target["version"].encode() in body, "Homepage notes do not identify the release")
    aax = target["aax_test_build"]
    aax_ref = public_json(API + "/git/ref/tags/" + aax["tag"])["object"]
    if aax_ref["type"] == "tag":
        aax_ref = public_json(API + "/git/tags/" + aax_ref["sha"])["object"]
    require(aax_ref["type"] == "commit", "Unresolved AAX test build tag")
    aax_release = public_json(API + "/releases/tags/" + aax["tag"])
    require(aax_release.get("prerelease") is True, "AAX test build must stay a pre-release")
    aax_assets = validate_release_metadata(aax, aax_release, aax_ref["sha"])
    for name, digest in aax["assets"].items():
        require(aax_assets[name]["digest"] == digest, "AAX test build digest changed: " + name)
    return {"tag": tag, "source_sha": ref["sha"], "linked_assets": len(target["assets"]),
            "aax_test_build_assets": len(aax["assets"])}


def validate_homepage_captures(target, lock, inventory, root):
    target = target.get("capture_release", target)
    path = "assets/chimera/screens-beta170-linux-provenance.json"
    require(path in lock["reviewed_files"], "Unreviewed released homepage screenshot provenance")
    proof = json.loads((root / path).read_text())
    require(proof["schema"] == 1 and proof["kind"] == "local-released-standalone-window-capture"
            and proof["platform"] == "linux-x86_64"
            and all(proof[k] == target[k] for k in ("tag", "version", "source_sha")),
            "Released homepage capture identity mismatch")
    package = f"SpectralForge-Chimera-{target['version']}-linux-x86_64.deb"
    require(proof["package"] == package and proof["package_digest"] == target["assets"][package],
            "Released homepage capture package mismatch")
    expected = {"matrix-hero-beta170-linux.png": "matrix-cabinet-room-crom-cruach",
                "easy-beta170-linux.png": "easy-view-crom-cruach",
                "head-atelier-beta170-linux.png": "classic-head-atelier-100",
                "head-matrix-beta170-linux.png": "matrix-head-crom-cruach",
                "pre-board-beta170-linux.png": "pre-board-crom-cruach",
                "post-rack-beta170-linux.png": "post-rack-crom-cruach",
                "dynamics-beta170-linux.png": "dynamics-multiband",
                "synth-beta170-linux.png": "synth-page",
                "creative-beta170-linux.png": "creative-gate-slicer",
                "tuner-beta170-linux.png": "precision-tuner",
                "rig-classic-beta170-linux.png": "classic-head-init",
                "rig-dual-beta170-linux.png": "dual-head-init",
                "cabinet-editor-beta170-linux.png": "cabinet-editor-rig-2-mic-a",
                "cab-room-beta170-linux.png": "dual-cab-room-panel"}
    # The cabinet editor is its own, smaller application window.
    sizes = {"cabinet-editor-beta170-linux.png": (1042, 820)}
    images = {}
    for record in proof["images"]:
        name = Path(record["path"]).name
        filename = "assets/chimera/" + name
        require(name in expected and filename == record["path"] and record["view"] == expected[name]
                and filename not in images, "Unrecognized released homepage capture")
        data = (root / filename).read_bytes()
        dimensions = sizes.get(name, (1188, 814))
        require(data[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                and struct.unpack(">II", data[16:24]) == (record["width"], record["height"]) == dimensions
                and hashlib.sha256(data).hexdigest() == record["sha256"] == lock["reviewed_files"].get(filename),
                "Released homepage capture bytes or dimensions differ: " + filename)
        images[filename] = record
    require(len(images) == len(expected), "Incomplete released homepage captures")
    for page in inventory:
        if page["file"] == "manual/chimera.html":
            continue
        for filename in images:
            captions = [item.get("alt", "") for item in page["links"]
                        if item["image"] and item["url"] == filename]
            require(len(captions) == 1 and target["version"] in captions[0] and "Linux" in captions[0]
                    and any(item["url"] == filename and not item["image"] for item in page["links"]),
                    f"Missing source-labeled full-size capture: {page['file']}: {filename}")
    return len(images)


def validate_local(lock, inventory, root=ROOT):
    require(lock.get("schema") == 1 and re.fullmatch(r"[0-9a-f]{40}", lock.get("source_sha", "")), "Invalid source lock")
    require(lock["tag"] == "v" + lock["version"], "Tag/version mismatch")
    require({(p["file"], p["lang"]) for p in inventory} ==
            ({("index.html", "en"), ("ko.html", "ko"), ("de.html", "de")}
             | {("manual/chimera.html", l) for l in ("en", "ko", "de")}), "Incomplete language rendering")
    homepage = homepage_release(root)
    for file, digest in lock["reviewed_files"].items():
        require(hashlib.sha256((root / file).read_bytes()).hexdigest() == digest,
                f"Content changed since source review; re-audit and update lock: {file}")
    require(hashlib.sha256(product_markup(root)).hexdigest() == lock["product_markup_sha256"],
            "Product markup changed since source review")
    homepage_captures = validate_homepage_captures(homepage, lock, inventory, root)
    validate_current_native_capture(lock, root)
    # Keep raw production artwork distinct from actual native UI evidence.
    for name, expected_kind in [
        ("heads-beta131-artwork-provenance.json", "artwork"),
        ("heads-beta131-native-provenance.json", "native")
    ]:
        provenance_path = "assets/chimera/" + name
        require(provenance_path in lock["reviewed_files"], "Unreviewed head image provenance")
        provenance = json.loads((root / provenance_path).read_text())
        image_source = lock["source_sha"] if expected_kind == "artwork" else lock.get("native_capture", lock)["source_sha"]
        require(provenance["source_sha"] == image_source, "Head images have a different source")
        records = provenance["images"]
        require(len(records) == (30 if expected_kind == "artwork" else 3), "Incomplete head image evidence")
        if expected_kind == "artwork":
            require({record["model_index"] for record in records} == set(range(31)) - {16},
                    "Artwork must cover every active amp exactly once")
        else:
            require({record["file"] for record in records} == {
                "assets/chimera/head-brit-edge-beta131.png",
                "assets/chimera/head-niflheimr-beta131.png",
                "assets/chimera/head-nastrond-beta131.png"}, "Unexpected native head evidence")
        for record in records:
            require(record["pixel_edits"] is False, "Head image has unreviewed pixel edits")
            if expected_kind == "artwork":
                path = record["source_path"]
                require(record["website_url"] == RAW + lock["source_sha"] + "/" + path
                        and lock["source_files"].get(path) == record["source_git_blob"]
                        and lock["images"].get(path) == record["source_git_blob"],
                        "Head artwork URL is not the locked unchanged production PNG")
                require(re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) and record["size_bytes"] > 0,
                        "Missing inspected source artwork digest")
            else:
                filename = record["file"]
                contents = (root / filename).read_bytes()
                require(len(contents) == record["size_bytes"]
                        and hashlib.sha256(contents).hexdigest() == record["sha256"]
                        and lock["reviewed_files"].get(filename) == record["sha256"],
                        "Head image bytes differ from reviewed evidence: " + filename)
    rig_provenance_path = "assets/chimera/rigs-beta131-native-provenance.json"
    require(rig_provenance_path in lock["reviewed_files"], "Unreviewed native preset provenance")
    rigs = json.loads((root / rig_provenance_path).read_text())
    validate_native_preset_observations(lock.get("native_capture", lock), rigs)
    expected_rigs = {
        "rigs-classic-crunch-beta131.png": (7, "Classic Crunch", 0, [1]),
        "rigs-dual-wrath-beta131.png": (35, "Feel My Wrath", 1, [17, 2]),
        "rigs-matrix-crom-cruach-beta131.png": (31, "Crom Cruach", 2, [14, 7, 2]),
    }
    require(len(rigs["images"]) == 3 and {record["artifact_path"] for record in rigs["images"]} == set(expected_rigs),
            "Incomplete native preset evidence")
    for record in rigs["images"]:
        settling = record["audio_settling"]
        require(settling["policy"] == "fixed 2250 paced callbacks; no CPU threshold, reset or retry"
                and settling["audio_thread"] is True and settling["blocks"] == 2250
                and settling["processed_audio_seconds"] == 12.0 and settling["wall_seconds"] >= 11.99,
                "Native presets require the reviewed fixed audio settling interval")
        filename = record["file"]
        contents = (root / filename).read_bytes()
        require(filename == "assets/chimera/" + record["artifact_path"]
                and (record["preset_index"], record["preset"], record["mode"],
                     [amp["model_index"] for amp in record["amps"]]) == expected_rigs[record["artifact_path"]]
                and record["native_peer"] is True and record["pixel_edits"] is False
                and (record["width"], record["height"]) == (1180, 780)
                and len(contents) == record["size_bytes"]
                and hashlib.sha256(contents).hexdigest() == record["sha256"]
                and lock["reviewed_files"].get(filename) == record["sha256"],
                "Native preset PNG differs from reviewed evidence: " + filename)
    image_prefix = RAW + lock["source_sha"] + "/"
    online_artwork = online_manual_artwork(lock)
    online_urls = {url: path for path, (url, _) in online_artwork.items()}
    added_artwork = set((lock.get("online_manual_artwork") or {}).get("added", {}))
    images = set()
    for page in inventory:
        if page["file"] == "manual/chimera.html":
            require(page["models"] == {"preModels": 51, "ampModels": 36, "postModels": 39}, "Rendered model count mismatch")
            require(page["presets"] == lock["counts"]["presets"], "Rendered preset count mismatch")
        else:
            validate_homepage_links(homepage, page)
            require(page["stats"] == homepage["stats"] == [36, 99, 3], "Homepage count mismatch")
        for item in page["links"]:
            url = item["url"]
            parsed = urlsplit(url)
            if page["file"] == "manual/chimera.html" and url.startswith(
                    (WEB + "/releases/download/", WEB + "/releases/tag/")):
                require(url == WEB + "/releases/tag/" + lock["tag"]
                        or url in {WEB + "/releases/download/" + lock["tag"] + "/" + n for n in lock["assets"]},
                        "Unexpected historical release link in manual")
            if item["image"] and parsed.scheme:
                is_manual = page["file"] == "manual/chimera.html"
                if is_manual and url in online_urls:
                    path = online_urls[url]
                else:
                    require(url.startswith(image_prefix), f"Image must use the reviewed full source SHA: {url}")
                    path = unquote(url[len(image_prefix):])
                    require(not is_manual or path not in online_artwork,
                            f"Online manual uses superseded artwork: {path}")
                require(path in lock["images"] or (is_manual and path in added_artwork), f"Unreviewed image: {path}")
                require(bool(item.get("alt")), f"Missing image description: {path}")
                images.add(path)
            if not parsed.scheme and parsed.path:
                local = (root / Path(page["file"]).parent / unquote(parsed.path)).resolve()
                require(local.is_relative_to(root.resolve()) and local.is_file(), f"Missing local reference: {page['file']}: {url}")
    require(images == set(lock["images"]) | added_artwork, "Image inventory changed; review the source lock")
    return {"rendered_languages": ["en", "ko", "de"], "remote_images": len(images), "linked_assets": len(homepage["assets"]),
            "released_homepage_captures": homepage_captures}


def online_manual_artwork(lock):
    override = lock.get("online_manual_artwork")
    if not override:
        return {}
    sha = override["source_sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", sha), "Mutable online artwork source")
    # "blobs" replace artwork the locked release also has; "added" is artwork of
    # models newer than the locked release, which its tag cannot contain.
    added = override.get("added", {})
    require(override["blobs"].keys() <= lock["images"].keys()
            and not added.keys() & lock["images"].keys(), "Invalid online artwork inventory")
    blobs = {**override["blobs"], **added}
    require(all(re.fullmatch(r"[0-9a-f]{40}", digest) for digest in blobs.values()),
            "Invalid online artwork inventory")
    return {path: (RAW + sha + "/" + path, digest) for path, digest in blobs.items()}


def validate_online_manual_artwork_public(lock):
    for path, (url, digest) in online_manual_artwork(lock).items():
        body, headers = fetch(url)
        headers = {k.lower(): v for k, v in headers.items()}
        require(headers.get("content-type", "").startswith("image/") and blob_sha(body) == digest,
                f"Online artwork bytes differ from reviewed source: {path}")


def validate_release_metadata(lock, release, tag_sha):
    require(release.get("draft") is False and bool(release.get("published_at")), "Release is not publicly published")
    require(release.get("tag_name") == lock["tag"], "Public release tag mismatch")
    require(release.get("html_url") == WEB + "/releases/tag/" + lock["tag"], "Release page mismatch")
    require(tag_sha == lock["source_sha"], "Published source differs from audited source; review final code, copy and artwork")
    assets = {}
    for asset in release.get("assets", []):
        require(asset["name"] not in assets, "Duplicate release asset")
        assets[asset["name"]] = asset
    for name in lock["assets"]:
        require(name in assets, f"Missing public release asset: {name}")
        asset = assets[name]
        require(asset.get("state") == "uploaded" and asset.get("size", 0) > 0, f"Incomplete release asset: {name}")
        require(asset.get("browser_download_url") == WEB + "/releases/download/" + lock["tag"] + "/" + name,
                f"Unexpected public download path: {name}")
        require(re.fullmatch(r"sha256:[0-9a-f]{64}", asset.get("digest") or ""), f"Missing asset digest: {name}")
    return assets


def validate_provenance(lock, candidate, run):
    require(candidate.get("revision") == lock["source_sha"] and candidate.get("version") == lock["version"]
            and candidate.get("tag") == lock["tag"], "Candidate provenance source/version mismatch")
    require(str(candidate.get("runId")) == str(run.get("id")) and run.get("head_sha") == lock["source_sha"]
            and run.get("status") == "completed" and run.get("conclusion") == "success", "Candidate build has not succeeded for this source")


def validate_weekly_publication(lock, documents, run):
    """Check the published source-bound receipt, not preparation-time approval flags."""
    body = documents["publication-decision.json"].encode("utf-8")
    require(hashlib.sha256(body).hexdigest() == lock["publication"]["decision_sha256"],
            "Published approval receipt differs from reviewed digest")
    decision = json.loads(body)
    candidate = json.loads(documents["candidate-source.json"])
    require(decision.get("schema") == "spectralforge.chimera.weekly-publication-decision"
            and decision.get("schema_version") == 1
            and decision.get("version") == lock["version"]
            and decision.get("revision", {}).get("commit_sha") == lock["source_sha"]
            and str(decision["revision"].get("run_id")) == str(candidate.get("runId"))
            and str(decision["revision"].get("run_attempt")) == str(candidate.get("runAttempt")),
            "Published approval source/build identity differs")
    require(all(decision.get(field) is True for field in
                ("publication_allowed", "release_approved", "publication_authorized")),
            "Published approval does not authorize this beta")
    acceptance = decision.get("owner_acceptance", {})
    require(decision.get("decision") == "OWNER_ACCEPTED_BETA_WITH_VALIDATION_GAPS"
            and all(acceptance.get(field) is True for field in
                    ("approved", "publication_authorized", "validation_gaps_accepted")),
            "Published beta validation gaps were not accepted")
    require(str(run.get("id")) == str(lock["publication"]["run_id"])
            and run.get("status") == "completed" and run.get("conclusion") == "success",
            "Publication workflow has not succeeded")


def parse_sums(text):
    result = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([a-fA-F0-9]{64})\s+\*?([^/\\]+)", line)
        require(match is not None, "Malformed SHA256SUMS entry")
        digest, name = match.groups()
        require(name not in result, "Duplicate SHA256SUMS entry")
        result[name] = digest.lower()
    return result


def validate_update(lock, update, sums, assets):
    require(update.get("version") == lock["version"] and update.get("schema") == 1 and update.get("channel") == "beta"
            and update.get("releaseUrl") == WEB + "/releases/tag/" + lock["tag"], "Wrong update manifest")
    expected = {("windows", "x86_64"): "win64-Setup.exe", ("macos", "universal"): "macos-universal.pkg", ("linux", "x86_64"): "linux-x86_64.deb"}
    seen = set()
    for item in update.get("assets", []):
        key = (item.get("platform"), item.get("arch"))
        require(key in expected and key not in seen, "Unexpected/duplicate update platform")
        seen.add(key)
        name = f"SpectralForge-Chimera-{lock['version']}-{expected[key]}"
        require(item.get("name") == name and item.get("url") == assets[name]["browser_download_url"]
                and item.get("sha256") == sums[name] and item.get("size") == assets[name]["size"], f"Update package mismatch: {name}")
    require(seen == set(expected), "Missing update platform")


def validate_public(lock):
    # No credentials: an authenticated view of a draft cannot pass as public.
    release = public_json(API + "/releases/tags/" + lock["tag"])
    ref = public_json(API + "/git/ref/tags/" + lock["tag"])["object"]
    for _ in range(8):
        if ref["type"] == "commit":
            break
        require(ref["type"] == "tag", "Unexpected tag object")
        ref = public_json(API + "/git/tags/" + ref["sha"])["object"]
    require(ref["type"] == "commit", "Unresolved annotated tag")
    assets = validate_release_metadata(lock, release, ref["sha"])
    tree = public_json(API + "/git/trees/" + ref["sha"] + "?recursive=1")
    require(not tree.get("truncated"), "Incomplete released source tree")
    blobs = {e["path"]: e["sha"] for e in tree["tree"] if e["type"] == "blob"}
    for path, digest in {**lock["source_files"], **lock["images"]}.items():
        require(blobs.get(path) == digest, f"Reviewed source/artwork differs at released tag: {path}")
    policy = public_json(RAW + ref["sha"] + "/Validation/release-policy.json")["release_scope"]
    require(policy.get("version") == lock["version"], "Release source version differs")
    if not lock.get("publication"):
        require(policy.get("release_approved") is True and policy.get("publication_authorized") is True,
                "Release source acceptance is not approved")
    documents = {}
    for name, spec in lock["assets"].items():
        url = assets[name]["browser_download_url"]
        if spec["kind"] == "package":
            _, headers = fetch(url, "HEAD")
            headers = {k.lower(): v for k, v in headers.items()}
            require("text/html" not in headers.get("content-type", ""), f"Download is an HTML page: {name}")
            if "content-length" in headers:
                require(int(headers["content-length"]) == assets[name]["size"], f"Public package size mismatch: {name}")
        else:
            body, _ = fetch(url)
            require(len(body) == assets[name]["size"] and "sha256:" + hashlib.sha256(body).hexdigest() == assets[name]["digest"], f"Document digest mismatch: {name}")
            if spec.get("source_path"):
                require(blob_sha(body) == lock["source_files"][spec["source_path"]], f"Published document differs from audited source: {name}")
            documents[name] = body.decode("utf-8-sig")
    candidate = json.loads(documents["candidate-source.json"])
    require(str(candidate.get("runId", "")).isdigit(), "Missing candidate run ID")
    run = public_json(API + "/actions/runs/" + str(candidate["runId"]))
    validate_provenance(lock, candidate, run)
    if lock.get("publication"):
        publication_run = public_json(API + "/actions/runs/" + str(lock["publication"]["run_id"]))
        validate_weekly_publication(lock, documents, publication_run)
    validate_current_native_capture_public(validate_current_native_capture(lock))
    sums = parse_sums(documents["SHA256SUMS.txt"])
    packages = {name for name, spec in lock["assets"].items() if spec["kind"] == "package"}
    require(set(sums) == packages, "Checksums must cover exactly five packages")
    for name, digest in sums.items():
        require(assets[name]["digest"] == "sha256:" + digest, f"Release/checksum disagreement: {name}")
    validate_update(lock, json.loads(documents["update-beta.json"]), sums, assets)
    require(not any(marker in documents["OPEN_BETA_RELEASE_NOTES.md"] for marker in
                    ("release preparation", "릴리즈 준비본", "The release remains in preparation")), "Public release notes still describe an unpublished candidate")
    manual_base = re.search(r"const ASSET=['\"]([^'\"]+)['\"]", documents["MANUAL.html"])
    manual_refs = {ref["sha"], lock["tag"]}
    if lock.get("published_manual_artwork_ref"):
        # The packaged manual retains a previous immutable art tag. Verify those
        # bytes also exist unchanged in the released product; never accept main.
        art_ref = lock["published_manual_artwork_ref"]
        require(re.fullmatch(r"v\d+\.\d+\.\d+-beta\.\d+", art_ref), "Mutable manual artwork reference")
        art_tree = public_json(API + "/git/trees/" + art_ref + "?recursive=1")
        require(not art_tree.get("truncated"), "Incomplete manual artwork tree")
        old_art = {e["path"]: e["sha"] for e in art_tree["tree"]
                   if e["type"] == "blob" and e["path"].startswith("Assets/Artwork/")
                   and e["path"].lower().endswith((".jpg", ".png", ".webp"))}
        require(old_art and all(blobs.get(path) == digest for path, digest in old_art.items()),
                "Packaged manual artwork differs from released product")
        manual_refs.add(art_ref)
    require(manual_base is not None and manual_base[1] in
            {RAW + value + "/Assets/Artwork/" for value in manual_refs},
            "Published manual artwork must match verified immutable source")

    artwork = json.loads((ROOT / "assets/chimera/heads-beta131-artwork-provenance.json").read_text())
    inspected_artwork = {record["source_path"]: record for record in artwork["images"]}

    def verify_image(item):
        path, digest = item
        body, headers = fetch(RAW + ref["sha"] + "/" + path)
        headers = {k.lower(): v for k, v in headers.items()}
        require(headers.get("content-type", "").startswith("image/") and blob_sha(body) == digest,
                f"Image bytes do not match released source: {path}")
        if path in inspected_artwork:
            record = inspected_artwork[path]
            require(len(body) == record["size_bytes"] and hashlib.sha256(body).hexdigest() == record["sha256"],
                    "Head artwork differs from inspected source bytes: " + path)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(verify_image, lock["images"].items()))
    return {"tag": lock["tag"], "source_sha": ref["sha"], "release_id": release["id"], "published_at": release["published_at"],
            "build_run": run["id"], "assets": len(lock["assets"]), "images": len(lock["images"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "mode": "offline" if args.offline else "public", "public_verified": False}
    try:
        lock = json.loads((ROOT / "assets/chimera-release.json").read_text())
        report["local"] = validate_local(lock, load_inventory())
        if not args.offline:
            report["public"] = validate_public(lock)
            report["homepage_public"] = validate_homepage_public(homepage_release())
            validate_online_manual_artwork_public(lock)
            report["public_verified"] = True
        report["status"] = "OFFLINE_PASS" if args.offline else "PUBLIC_PASS"
    except Exception as error:
        report.update(status="BLOCKED", error=f"{type(error).__name__}: {error}")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    sys.exit(main())
