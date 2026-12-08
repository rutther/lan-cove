"""Localized service errors. Keys and interpolation limits belong to the service."""
import json
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def english_errors():
    path = Path(__file__).with_name("static") / "errors-en.json"
    return json.loads(path.read_text(encoding="utf-8"))


def error_message(message, language):
    if language != "en":
        return message
    english = english_errors().get(message)
    if english is not None:
        return english
    for pattern, template in (
        (r"这个字段最多可用 (\d+) 个字符。", "This field accepts up to {} characters."),
        (r"一个场景可保存 1 到 (\d+) 个部件。", "A scene can contain 1 to {} parts."),
        (r"找不到原资料库 (.+)。请连接原磁盘后重试。", "Original library not found at {}. Reconnect the original drive and retry."),
        (r"资料库请求失败（HTTP (\d+)），请核对库身份、项目授权和源件状态。",
         "Library request failed (HTTP {}). Check the library identity, project authorization, and original files."),
    ):
        match = re.fullmatch(pattern, message)
        if match:
            return template.format(match[1])
    return message
