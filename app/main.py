from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, List, Tuple, Union
import re

app = FastAPI(title="JSON Path Extractor")


class ExtractRequest(BaseModel):
    data: Any
    path: str


BracketToken = Tuple[str, Union[int, str]]  # (type, value) where type in {"index", "key"}


def parse_path(path: str) -> List[BracketToken]:
    """
    Парсит путь форматов:
    - ['key'] ["key"] [0]
    - key.key2[0]['k']
    - ["1"][0]['key']
    Допускаются пробелы: [ 0 ] , [' a ']
    Возвращает список токенов: ("key", str) или ("index", int)
    """

    tokens: List[BracketToken] = []
    i = 0
    n = len(path)

    def skip_ws(j: int) -> int:
        while j < n and path[j].isspace():
            j += 1
        return j

    def parse_identifier(j: int) -> Tuple[str, int]:
        # допускаем a.b.c в начале без кавычек
        start = j
        while j < n and (path[j].isalnum() or path[j] in ('_', '-')):
            j += 1
        if j == start:
            raise ValueError(f"Ожидался идентификатор на позиции {j}")
        return path[start:j], j

    # Поддержка короткой формы: key.sub[0]
    i = skip_ws(i)
    if i < n and path[i] not in ['[']:
        # читаем первое имя до [. или конца или .
        name, i = parse_identifier(i)
        tokens.append(("key", name))
        i = skip_ws(i)
        while i < n and path[i] == '.':
            i += 1
            i = skip_ws(i)
            name, i = parse_identifier(i)
            tokens.append(("key", name))
            i = skip_ws(i)

    # Основной цикл для скобок
    while True:
        i = skip_ws(i)
        if i >= n:
            break
        if path[i] != '[':
            raise ValueError(f"Ожидалась '[' на позиции {i}")
        i += 1
        i = skip_ws(i)

        if i < n and path[i] in ('"', "'"):
            quote = path[i]
            i += 1
            start = i
            buf = []
            while i < n:
                ch = path[i]
                if ch == '\\':
                    if i + 1 < n:
                        buf.append(path[i+1])
                        i += 2
                        continue
                    else:
                        raise ValueError("Незавершенный escape в строковом ключе")
                if ch == quote:
                    key = ''.join(buf)
                    i += 1
                    break
                buf.append(ch)
                i += 1
            else:
                raise ValueError("Незакрытая кавычка в строковом ключе")
            i = skip_ws(i)
            if i >= n or path[i] != ']':
                raise ValueError(f"Ожидалась ']' после ключа на позиции {i}")
            i += 1
            tokens.append(("key", key))
        else:
            # число индекса
            m = re.match(r"[-+]?\d+", path[i:])
            if not m:
                raise ValueError(f"Ожидался индекс или строковый ключ на позиции {i}")
            num_str = m.group(0)
            i += len(num_str)
            i = skip_ws(i)
            if i >= n or path[i] != ']':
                raise ValueError(f"Ожидалась ']' после индекса на позиции {i}")
            i += 1
            idx = int(num_str)
            tokens.append(("index", idx))

    return tokens


def extract(data: Any, tokens: List[BracketToken]) -> Any:
    cur = data
    for ttype, val in tokens:
        if ttype == "key":
            if not isinstance(cur, dict):
                raise KeyError(f"Ожидался объект (dict), но встретилось {type(cur).__name__}")
            if val not in cur:
                raise KeyError(f"Ключ '{val}' не найден")
            cur = cur[val]
        else:  # index
            if not isinstance(cur, list):
                raise KeyError(f"Ожидался список (list), но встретилось {type(cur).__name__}")
            if val < 0 or val >= len(cur):
                raise IndexError(f"Индекс {val} вне диапазона 0..{len(cur)-1}")
            cur = cur[val]
    return cur


@app.post("/extract")
async def extract_value(req: ExtractRequest):
    try:
        tokens = parse_path(req.path)
        result = extract(req.data, tokens)
        return {"result": result}
    except (ValueError, KeyError, IndexError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/")
async def root():
    return {"status": "ok", "docs": "/docs"}
