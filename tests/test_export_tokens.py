"""Unit coverage for engine/theme/export_tokens.py.

The exporter is stdlib-only and loaded by path, matching the other engine
unit tests. Each test writes to a temporary directory, so the repository's
engine/dist files are not touched.
"""

import importlib.util
import json
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "engine" / "theme" / "export_tokens.py"


def load_exporter():
    spec = importlib.util.spec_from_file_location("export_tokens", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


exporter = load_exporter()


def test_export_writes_valid_json_and_css(tmp_path):
    json_path, css_path = exporter.export_tokens(dist_dir=tmp_path)

    payload = json.loads(Path(json_path).read_text(encoding="utf-8"))
    assert payload["version"] == "8.0"
    assert payload["engine"].startswith("NJ Studio OS v8.0")
    assert payload["masterVaultAssets"]
    assert payload["gsapEasings"]
    assert payload["cinemaProModules"]
    assert len(payload["stylePacks"]) == 43
    assert "ObsidianGold" in payload["stylePacks"]

    pack = payload["stylePacks"]["ObsidianGold"]
    assert set(pack) == {
        "id",
        "number",
        "label",
        "mode",
        "palette",
        "typography",
        "texture",
        "motion",
    }
    assert pack["id"] == "ObsidianGold"
    assert pack["number"] == 1
    assert pack["palette"]["accentPrimary"] == "#D4AF37"
    assert pack["typography"]["headline"] == "Inter"
    assert pack["texture"]["grainFps"] == 24.0

    css = Path(css_path).read_text(encoding="utf-8")
    assert ":root {" in css
    assert ".theme-ObsidianGold {" in css
    assert "--accentPrimary: #D4AF37;" in css
    assert ".cinema-spatial-world {" in css
    assert ".master-halation-overlay {" in css


def test_missing_theme_tokens_file_fails_with_clear_message(tmp_path):
    missing = tmp_path / "does-not-exist" / "ThemeTokens.ts"
    dist = tmp_path / "dist"

    with pytest.raises(FileNotFoundError, match="Theme tokens file not found"):
        exporter.export_tokens(theme_tokens_path=missing, dist_dir=dist)

    assert not dist.exists()


def test_invalid_theme_tokens_content_fails_with_clear_message(tmp_path):
    source = tmp_path / "ThemeTokens.ts"
    source.write_text("export const NOT_A_THEME_PACK = true;\n", encoding="utf-8")
    dist = tmp_path / "dist"

    with pytest.raises(ValueError, match="No style packs found"):
        exporter.export_tokens(theme_tokens_path=source, dist_dir=dist)

    assert not dist.exists()


def test_repeated_exports_are_deterministic(tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    first_json, first_css = exporter.export_tokens(dist_dir=first_dir)
    second_json, second_css = exporter.export_tokens(dist_dir=second_dir)

    assert Path(first_json).read_bytes() == Path(second_json).read_bytes()
    assert Path(first_css).read_bytes() == Path(second_css).read_bytes()
