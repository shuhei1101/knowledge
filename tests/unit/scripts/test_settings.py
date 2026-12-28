"""scripts/_settings.py の単体テスト。"""

from collections.abc import Callable
from pathlib import Path

import pytest

from _settings import DEFAULTS_FILE, REPO_ROOT, Limit, SettingsError, load_limits, read_settings

# 既定値のファイルを持つリポジトリの直下を作る関数
type SettingsRoot = Callable[[], Path]

# 2 つのキーを持つ既定値
_DEFAULTS = "timeouts:\n  a:\n    limit_sec: 10\n  b:\n    limit_sec: 20\n"


def _write_limit(path: Path, name: str, value: str) -> None:
    """timeouts.{name}.limit_sec のみを持つ設定ファイルを作る。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"timeouts:\n  {name}:\n    limit_sec: {value}\n", encoding="utf-8")


def _seconds(root: Path) -> list[float]:
    """2 つのキーの上限の秒数を、a・b の順に返却する。"""
    keys = ["timeouts.a.limit_sec", "timeouts.b.limit_sec"]
    return [limit.sec for limit in load_limits(keys, root=root).values()]


@pytest.fixture
def settings_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SettingsRoot:
    """端末の設定を参照しない状態にし、既定値のファイルを持つリポジトリの直下を作る関数を返却する。"""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("KNOWLEDGE_CONFIG", raising=False)

    def _create() -> Path:
        root = tmp_path / "repo"
        (root / "config").mkdir(parents=True)
        (root / DEFAULTS_FILE).write_text(_DEFAULTS, encoding="utf-8")
        return root

    return _create


def test_load_limits(settings_root: SettingsRoot) -> None:
    """既定値のみを読み込む（正常系）。"""
    # 準備
    root = settings_root()
    # 実行
    result = load_limits(["timeouts.a.limit_sec"], root=root)
    # 検証
    assert result == {"timeouts.a.limit_sec": Limit(key="timeouts.a.limit_sec", sec=10.0)}


def test_load_limits_when_overridden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, settings_root: SettingsRoot
) -> None:
    """後のファイルの値を優先する（正常系）。"""
    # 準備
    root = settings_root()
    # 実行
    _write_limit(tmp_path / "xdg/knowledge/settings.yaml", "a", "11")
    user = _seconds(root)
    _write_limit(root / "settings.local.yaml", "a", "12.5")
    local = _seconds(root)
    _write_limit(tmp_path / "once.yaml", "a", "13")
    monkeypatch.setenv("KNOWLEDGE_CONFIG", str(tmp_path / "once.yaml"))
    once = _seconds(root)
    # 検証
    assert user == [11.0, 20.0]
    assert local == [12.5, 20.0]
    assert once == [13.0, 20.0]


def test_load_limits_when_unknown_key(
    capsys: pytest.CaptureFixture[str], settings_root: SettingsRoot
) -> None:
    """既定値に無いキーを使用しない（正常系）。"""
    # 準備
    root = settings_root()
    _write_limit(root / "settings.local.yaml", "unknown", "5")
    # 実行
    result = _seconds(root)
    # 検証
    lines = capsys.readouterr().err.splitlines()
    assert result == [10.0, 20.0]
    assert len(lines) == 1
    assert lines[0].startswith(f"{root / 'settings.local.yaml'}: timeouts.unknown.limit_sec: ")


def test_load_limits_when_defaults_missing(settings_root: SettingsRoot) -> None:
    """既定値のファイルが無い（異常系）。"""
    # 準備
    root = settings_root()
    (root / DEFAULTS_FILE).unlink()
    # 実行・検証
    with pytest.raises(SettingsError, match=r"config/defaults\.yaml: -: ファイルがありません"):
        load_limits(["timeouts.a.limit_sec"], root=root)


def test_load_limits_when_env_file_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, settings_root: SettingsRoot
) -> None:
    """環境変数が指すファイルが無い（異常系）。"""
    # 準備
    root = settings_root()
    monkeypatch.setenv("KNOWLEDGE_CONFIG", str(tmp_path / "none.yaml"))
    # 実行・検証
    with pytest.raises(SettingsError, match=r"none\.yaml: -: .*KNOWLEDGE_CONFIG"):
        load_limits(["timeouts.a.limit_sec"], root=root)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("0", id="zero"),
        pytest.param("-1", id="negative"),
        pytest.param("true", id="bool"),
        pytest.param('"60"', id="string"),
        pytest.param("", id="empty"),
        pytest.param(".nan", id="nan"),
        pytest.param(".inf", id="infinity"),
    ],
)
def test_load_limits_when_value_invalid(settings_root: SettingsRoot, value: str) -> None:
    """許可する範囲に無い値（異常系）。"""
    # 準備
    root = settings_root()
    _write_limit(root / "settings.local.yaml", "a", value)
    # 実行・検証
    with pytest.raises(SettingsError, match=r"settings\.local\.yaml: timeouts\.a\.limit_sec: "):
        load_limits(["timeouts.a.limit_sec"], root=root)


def test_load_limits_when_key_missing(settings_root: SettingsRoot) -> None:
    """既定値に無いキーを指定した（異常系）。"""
    # 準備
    root = settings_root()
    # 実行・検証
    with pytest.raises(SettingsError, match=r"timeouts\.none\.limit_sec: 既定値がありません"):
        load_limits(["timeouts.none.limit_sec"], root=root)


def test_load_limits_when_repository_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """リポジトリの既定値が入れ子の待ちの関係を満たす（正常系）。"""
    # 準備
    monkeypatch.setenv("KNOWLEDGE_CONFIG", str(REPO_ROOT / DEFAULTS_FILE))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    inner = [
        "timeouts.build_pages.limit_sec",
        "timeouts.check_all.limit_sec",
        "timeouts.write_check.limit_sec",
    ]
    # 実行
    defaults = read_settings(REPO_ROOT / DEFAULTS_FILE)
    sample = read_settings(REPO_ROOT / "config/settings.sample.yaml")
    longest = max(limit.sec for limit in load_limits(inner).values())
    outer = load_limits(["timeouts.tests.script.limit_sec"])["timeouts.tests.script.limit_sec"]
    # 検証
    assert defaults is not None
    assert sample is not None
    assert list(sample) == list(defaults)
    assert outer.sec >= longest * 1.5


def test_read_settings(tmp_path: Path) -> None:
    """入れ子のキーをつなぐ（正常系）。"""
    # 準備
    path = tmp_path / "settings.yaml"
    path.write_text(
        "timeouts:\n  a:\n    limit_sec: 1\n    b:\n      limit_sec: 2\n", encoding="utf-8"
    )
    # 実行
    result = read_settings(path)
    # 検証
    assert result == {"timeouts.a.limit_sec": 1, "timeouts.a.b.limit_sec": 2}


def test_read_settings_when_empty(tmp_path: Path) -> None:
    """中身が空のファイル（正常系）。"""
    # 準備
    path = tmp_path / "settings.yaml"
    path.write_text("# コメントのみ\n", encoding="utf-8")
    # 実行
    result = read_settings(path)
    # 検証
    assert result == {}


def test_read_settings_when_missing(tmp_path: Path) -> None:
    """ファイルが無い（正常系）。"""
    # 実行
    result = read_settings(tmp_path / "none.yaml")
    # 検証
    assert result is None


def test_read_settings_when_broken(tmp_path: Path) -> None:
    """YAML として読み込めない（異常系）。"""
    # 準備
    path = tmp_path / "settings.yaml"
    path.write_text("timeouts: [\n", encoding="utf-8")
    # 実行・検証
    with pytest.raises(SettingsError, match=r"settings\.yaml: -: 読み込めません: "):
        read_settings(path)


def test_read_settings_when_not_mapping(tmp_path: Path) -> None:
    """最上位が配列（異常系）。"""
    # 準備
    path = tmp_path / "settings.yaml"
    path.write_text("- a\n", encoding="utf-8")
    # 実行・検証
    with pytest.raises(SettingsError, match="最上位がマッピングではありません"):
        read_settings(path)
