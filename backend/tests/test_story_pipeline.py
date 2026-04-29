"""E2E backend tests for Multi-Agent Story-to-Video API."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://narrative-to-visual-1.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

# Known pre-run smoke story (supplied by main agent)
SMOKE_ID = "45afeebc-03db-4e73-b1c4-1cdda3f5cc8c"


# ---------- Fixtures ----------

@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def new_story_id(session):
    """Start a new pipeline; reused by downstream tests."""
    payload = {
        "input_text": "A tiny robot wanders a moonlit desert searching for a lost melody that once belonged to a vanished civilization.",
        "max_scenes": 3,
        "seed_id": None,
        "voice": "fable",
    }
    r = session.post(f"{API}/stories", json=payload, timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "id" in data and data["status"] == "pending"
    return data["id"]


# ---------- Health & seeds ----------

def test_health(session):
    r = session.get(f"{API}/", timeout=15)
    assert r.status_code == 200
    d = r.json()
    assert d["ok"] is True
    assert d["ffmpeg"] is True
    assert d["service"] == "story-to-video"


def test_seeds(session):
    r = session.get(f"{API}/seeds", timeout=15)
    assert r.status_code == 200
    seeds = r.json()
    assert isinstance(seeds, list) and len(seeds) == 3
    cats = {s["category"] for s in seeds}
    assert cats == {"linear", "ambiguous", "dialogue-heavy"}
    ids = {s["id"] for s in seeds}
    assert ids == {"linear-lighthouse", "ambiguous-clocktower", "dialogue-scifi-mars"}
    for s in seeds:
        assert len(s["text"]) > 20
        assert s["label"]


# ---------- Pre-run smoke story deep validation ----------

def test_smoke_story_complete(session):
    r = session.get(f"{API}/stories/{SMOKE_ID}", timeout=20)
    assert r.status_code == 200
    s = r.json()
    assert s["status"] == "done"
    assert all(st["status"] == "done" for st in s["stages"])
    assert len(s["stages"]) == 6
    stage_names = [st["name"] for st in s["stages"]]
    assert stage_names == ["narrative_parser", "script_builder", "visual_planner",
                           "image_gen", "tts", "video"]

    # Parsed narrative
    pn = s["parsed_narrative"]
    assert pn and pn["title"] and pn["characters"]
    scenes = pn["scenes"]
    assert 3 <= len(scenes) <= s["max_scenes"]
    for sc in scenes:
        assert 4 <= sc["duration_seconds"] <= 8, f"bad duration {sc['duration_seconds']}"

    # Screenplay
    sp = s["screenplay"]
    assert sp["title"] and sp["logline"] and sp["blocks"]
    for b in sp["blocks"]:
        assert b["slug_line"] and b["action"]

    # Visual plans
    vp = s["visual_plans"]
    assert len(vp) == len(scenes)
    for v in vp:
        assert v["image_prompt"] and v["narration"] and v["camera_angle"] and v["color_palette"]

    # Scene assets
    assets = s["scene_assets"]
    assert len(assets) == len(scenes)
    for a in assets:
        assert a["image_path"] and a["image_path"].endswith(".png")
        assert a["audio_path"] and a["audio_path"].endswith(".mp3")

    # Video
    assert s["video_path"] and s["video_path"].endswith("final.mp4")


def test_smoke_story_trace(session):
    r = session.get(f"{API}/stories/{SMOKE_ID}/trace", timeout=20)
    assert r.status_code == 200
    events = r.json()
    assert len(events) >= 10
    agents = {e["agent"] for e in events}
    # Required agents per spec
    for expected in ("narrative_parser", "script_builder", "visual_planner",
                     "image_gen", "tts", "video"):
        assert expected in agents, f"missing agent {expected}; got {agents}"
    # chronological
    ts = [e["timestamp"] for e in events]
    assert ts == sorted(ts)
    # latency_ms present for success events
    success_events = [e for e in events if e["stage"] == "success"]
    assert any(e.get("latency_ms") is not None for e in success_events)


def test_smoke_story_screenplay_endpoint(session):
    r = session.get(f"{API}/stories/{SMOKE_ID}/screenplay", timeout=15)
    assert r.status_code == 200
    sp = r.json()
    assert sp["title"]
    assert sp["logline"]
    assert len(sp["blocks"]) >= 3
    for b in sp["blocks"]:
        assert "slug_line" in b and "action" in b and "dialogue" in b


def test_smoke_story_visual_plans_endpoint(session):
    r = session.get(f"{API}/stories/{SMOKE_ID}/visual-plans", timeout=15)
    assert r.status_code == 200
    plans = r.json()
    assert len(plans) >= 3
    for p in plans:
        assert p["image_prompt"] and p["narration"]
        assert p["camera_angle"] and p["color_palette"]


def test_stories_list_sorted(session):
    r = session.get(f"{API}/stories", timeout=15)
    assert r.status_code == 200
    items = r.json()
    assert isinstance(items, list)
    assert len(items) >= 1
    # sorted desc by created_at
    for a, b in zip(items, items[1:]):
        assert a["created_at"] >= b["created_at"]
    for it in items:
        assert "id" in it and "title" in it and "status" in it


# ---------- Media serving ----------

def test_media_png(session):
    r = session.get(f"{API}/media/{SMOKE_ID}/scene_1.png", timeout=30)
    assert r.status_code == 200
    # Image magic - accept PNG or JPEG (known issue: Nano Banana returns JPEG saved as .png)
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n" or r.content[:3] == b"\xff\xd8\xff"


def test_media_mp3(session):
    r = session.get(f"{API}/media/{SMOKE_ID}/scene_1.mp3", timeout=30)
    assert r.status_code == 200
    assert len(r.content) > 1000


def test_media_mp4(session):
    r = session.get(f"{API}/media/{SMOKE_ID}/final.mp4", timeout=60)
    assert r.status_code == 200
    assert len(r.content) > 10000


def test_media_path_traversal(session):
    # path traversal attempt
    r = session.get(f"{API}/media/xxx/..%2F..%2F..%2Fetc%2Fpasswd",
                    allow_redirects=False, timeout=15)
    assert r.status_code in (400, 404), f"got {r.status_code}"


def test_media_missing_file(session):
    r = session.get(f"{API}/media/{SMOKE_ID}/does_not_exist.png", timeout=15)
    assert r.status_code == 404


# ---------- New story pipeline ----------

def test_create_story_returns_pending(new_story_id):
    assert new_story_id
    assert len(new_story_id) >= 10


@pytest.mark.timeout(300)
def test_new_story_completes_within_window(session, new_story_id):
    deadline = time.time() + 240  # 4 minutes
    last = None
    while time.time() < deadline:
        r = session.get(f"{API}/stories/{new_story_id}", timeout=20)
        assert r.status_code == 200
        last = r.json()
        if last["status"] in ("done", "error"):
            break
        time.sleep(5)
    assert last is not None
    assert last["status"] == "done", f"final status={last['status']}, error={last.get('error')}, stages={[(s['name'],s['status'],s.get('error')) for s in last['stages']]}"
    assert all(st["status"] == "done" for st in last["stages"])
    assert last["video_path"]
    assert len(last["scene_assets"]) == 3
    # duration bounds
    for sc in last["parsed_narrative"]["scenes"]:
        assert 4 <= sc["duration_seconds"] <= 8


def test_new_story_trace_has_all_agents(session, new_story_id):
    r = session.get(f"{API}/stories/{new_story_id}/trace", timeout=20)
    assert r.status_code == 200
    events = r.json()
    agents = {e["agent"] for e in events}
    for a in ("narrative_parser", "script_builder", "visual_planner",
              "image_gen", "tts", "video"):
        assert a in agents
    # At least 3 image_gen and 3 tts events (one per scene)
    img_success = [e for e in events if e["agent"] == "image_gen" and e["stage"] == "success"]
    tts_success = [e for e in events if e["agent"] == "tts" and e["stage"] == "success"]
    assert len(img_success) >= 3
    assert len(tts_success) >= 3


# ---------- Error paths ----------

def test_get_unknown_story_404(session):
    r = session.get(f"{API}/stories/does-not-exist-xyz", timeout=15)
    assert r.status_code == 404


def test_create_story_validation(session):
    r = session.post(f"{API}/stories", json={"input_text": "short", "max_scenes": 3}, timeout=15)
    assert r.status_code == 422
    r = session.post(f"{API}/stories", json={"input_text": "x" * 50, "max_scenes": 99}, timeout=15)
    assert r.status_code == 422
