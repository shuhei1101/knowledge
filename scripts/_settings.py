"""設定ファイルを重ねて、子プロセスなどを待つ上限を読み込む。

既定値・端末ごとの値・checkout ごとの値・環境変数が指すファイルの順に、キー単位で上書きする。
値の種類が上限の秒数のみで、書き込みのたびに起動するスクリプトの import 時間を増やさないため、
pydantic-settings などの依存を追加しない。
"""

import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ruamel.yaml.error import YAMLError

from _common import as_mapping, load_safe

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

# スクリプトと同じリポジトリの直下
REPO_ROOT = Path(__file__).resolve().parents[1]

# 全てのキーを持つ既定値のファイル（リポジトリの直下から）
DEFAULTS_FILE = "config/defaults.yaml"

# checkout ごとに上書きする値のファイル（リポジトリの直下から）
LOCAL_FILE = "settings.local.yaml"

# その実行のみ上書きするファイルのパスを持つ環境変数
CONFIG_ENV = "KNOWLEDGE_CONFIG"

# ファイル全体の誤りを表すキー
_WHOLE_FILE = "-"


@dataclass(frozen=True, slots=True, kw_only=True)
class Limit:
    """待ちの上限。"""

    # 設定のキー（時間切れのエラーに出す）
    key: str
    # 上限（秒）
    sec: float


class SettingsError(Exception):
    """設定ファイルを読み込めないか、値が許可する範囲に無い。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def load_limits(keys: Sequence[str], *, root: Path = REPO_ROOT) -> dict[str, Limit]:
    """設定ファイルを重ね、指定したキーの上限を返却する。"""
    defaults_path = root / DEFAULTS_FILE
    defaults = read_settings(defaults_path)
    if defaults is None:
        raise _settings_error(defaults_path, _WHOLE_FILE, "ファイルがありません")

    # キーごとに、値と読み込み元のファイルを持つ
    merged = {key: (value, defaults_path) for key, value in defaults.items()}
    for path, values in _read_overrides(root):
        for key, value in values.items():
            # 既定値にあるキーか
            if key in merged:
                # ある: 後のファイルの値を優先する
                merged[key] = (value, path)
            else:
                # 無い: 別のブランチのキーの場合があるため、知らせるのみで続ける
                print(f"{path}: {key}: 既定値に無いキーのため使用しません", file=sys.stderr)

    seconds = {key: _to_seconds(key, value, path) for key, (value, path) in merged.items()}
    limits: dict[str, Limit] = {}
    for key in keys:
        if key not in seconds:
            raise _settings_error(defaults_path, key, "既定値がありません")
        limits[key] = Limit(key=key, sec=seconds[key])
    return limits


def read_settings(path: Path) -> dict[str, object] | None:
    """設定ファイル 1 つを、キーを . でつないだ名前と値の対応にする。ファイルが無ければ None を返却する。"""
    try:
        data = load_safe(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, YAMLError) as error:
        reason = f"読み込めません: {str(error).splitlines()[0]}"
        raise _settings_error(path, _WHOLE_FILE, reason) from error
    # 中身が空のファイルは、上書きする値を持たない
    if data is None:
        return {}
    mapping = as_mapping(data)
    if mapping is None:
        raise _settings_error(path, _WHOLE_FILE, "最上位がマッピングではありません")
    return dict(_flatten(mapping))


def _read_overrides(root: Path) -> Iterator[tuple[Path, dict[str, object]]]:
    """既定値を上書きするファイルを、優先度の低い順に読み込む。"""
    config_home = os.environ.get("XDG_CONFIG_HOME")
    home = Path(config_home) if config_home else Path.home() / ".config"
    # 端末ごとの値と checkout ごとの値は、ファイルが無ければ飛ばす
    for path in (home / "knowledge" / "settings.yaml", root / LOCAL_FILE):
        values = read_settings(path)
        if values is not None:
            yield path, values
    # 環境変数で指定したファイルは、指定の誤りに気づけるように、無ければエラーにする
    specified = os.environ.get(CONFIG_ENV)
    if specified:
        path = Path(specified)
        values = read_settings(path)
        if values is None:
            reason = f"ファイルがありません（環境変数 {CONFIG_ENV}）"
            raise _settings_error(path, _WHOLE_FILE, reason)
        yield path, values


def _flatten(mapping: Mapping[str, object], prefix: str = "") -> Iterator[tuple[str, object]]:
    """入れ子のマッピングをたどり、キーを . でつないだ名前と値を順に返却する。"""
    for key, value in mapping.items():
        name = f"{prefix}{key}"
        child = as_mapping(value)
        # マッピングは中をたどり、それ以外は値にする
        if child is None:
            yield name, value
        else:
            yield from _flatten(child, f"{name}.")


def _to_seconds(key: str, value: object, path: Path) -> float:
    """値を検証して秒数にする。0 より大きい有限の数でなければ SettingsError を送出する。"""
    # bool は int の一種のため、数として扱わない
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not math.isfinite(value)
        or value <= 0
    ):
        raise _settings_error(path, key, f"0 より大きい数ではありません（{value}）")
    return float(value)


def _settings_error(path: Path, key: str, reason: str) -> SettingsError:
    """{ファイル}: {キー}: {理由} の書式の例外を作る。"""
    return SettingsError(f"{path}: {key}: {reason}")
