"""Upload a model or image to Roblox through Open Cloud and print its asset ID.

  python tools/upload_model.py models/oven.fbx --name "Brick Oven"          shows the plan
  python tools/upload_model.py models/oven.fbx --name "Brick Oven" --yes    uploads it

Set these environment variables first:
  ROBLOX_ASSET_KEY    API key with Assets read and write
  ROBLOX_CREATOR      user:123456 or group:123456
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE = "https://apis.roblox.com/assets/v1/"
TYPES = {".fbx": ("Model", "model/fbx"), ".glb": ("Model", "model/gltf-binary"),
         ".png": ("Image", "image/png"), ".jpg": ("Image", "image/jpeg"),
         ".ogg": ("Audio", "audio/ogg"), ".mp3": ("Audio", "audio/mpeg"), ".wav": ("Audio", "audio/wav"), ".flac": ("Audio", "audio/flac")}
MAX_BYTES = 20 * 1024 * 1024


def send(path, key, body=None, content_type=None):
    headers = {"x-api-key": key}
    if content_type:
        headers["Content-Type"] = content_type
    for attempt in range(5):
        try:
            req = urllib.request.Request(BASE + path, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            # Only retry an upload when Roblox clearly didn't accept it, so nothing gets made twice.
            if err.code == 429 or (err.code >= 500 and body is None):
                time.sleep(float(err.headers.get("retry-after") or 2 ** attempt))
                continue
            sys.exit(f"Roblox said {err.code}: {err.read().decode(errors='replace')[:400]}")
        except urllib.error.URLError as err:
            sys.exit(f"Connection failed: {err.reason}. Check your inventory before uploading again.")
    sys.exit("Roblox is still rate limiting. Try again later.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--name", required=True)
    ap.add_argument("--yes", action="store_true", help="really upload")
    args = ap.parse_args()
    if args.file.suffix.lower() not in TYPES:
        sys.exit("Use an .fbx, .glb, .png, .jpg, .ogg, .mp3, .wav or .flac file.")
    data = args.file.read_bytes()
    if len(data) > MAX_BYTES:
        sys.exit("File is over Roblox's 20 MB limit.")
    kind, mime = TYPES[args.file.suffix.lower()]
    owner, _, owner_id = os.environ.get("ROBLOX_CREATOR", "").partition(":")
    if owner not in ("user", "group") or not owner_id.isdigit():
        sys.exit("Set ROBLOX_CREATOR to user:YOUR_ID or group:YOUR_ID.")
    print(f"{args.file.name} -> {kind} '{args.name}' owned by {owner} {owner_id} ({len(data) / 1024:.0f} KB)")
    if not args.yes:
        print("Nothing uploaded. Add --yes to upload.")
        return
    key = os.environ.get("ROBLOX_ASSET_KEY") or sys.exit("Set ROBLOX_ASSET_KEY.")

    request = json.dumps({"assetType": kind, "displayName": args.name, "description": args.name,
                          "creationContext": {"creator": {f"{owner}Id": owner_id}}})
    mark = uuid.uuid4().hex
    body = (f'--{mark}\r\nContent-Disposition: form-data; name="request"\r\n\r\n{request}\r\n'
            f'--{mark}\r\nContent-Disposition: form-data; name="fileContent"; '
            f'filename="asset{args.file.suffix.lower()}"\r\n'
            f"Content-Type: {mime}\r\n\r\n").encode() + data + f"\r\n--{mark}--\r\n".encode()
    op = send("assets", key, body, f"multipart/form-data; boundary={mark}")
    for i in range(20):
        if op.get("done"):
            break
        time.sleep(min(2 ** i, 15))
        op = send(op["path"], key)
    else:
        sys.exit(f"Still processing. Operation: {op.get('path')}")
    if "error" in op:
        sys.exit(f"Upload failed: {op['error'].get('message')}")
    asset = op["response"]
    state = (asset.get("moderationResult") or {}).get("moderationState", "unknown")
    print(f"ASSET {asset['assetId']}  rbxassetid://{asset['assetId']}  moderation: {state}")
    if "reject" in state.lower():
        sys.exit("Roblox moderation rejected it.")


if __name__ == "__main__":
    main()
