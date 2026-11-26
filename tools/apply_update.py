"""update/ 의 zip 을 저장소에 적용 — DTME tools/apply_update.py(v0.19.9) 그대로 가져옴(DTMM 11/26, 세 앱 같은 규칙).
사장님은 zip 하나만 올리고 Commit.
zip = 저장소와 같은 폴더 구조. `_delete.txt`(zip 맨 위, 한 줄에 하나) = 지울 파일. 적용 뒤 zip 은 지움.
거부: 저장소 밖 경로(절대 경로 · ..) · .github/ · .git/ · update/ · 링크(symlink) · 너무 큼(풀었을 때 300MB 넘음).
사용: python tools/apply_update.py <저장소 폴더>  → update/*.zip 을 이름 순으로 적용, 결과 출력. 실패 = 종료 코드 1."""
from __future__ import annotations

import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

DELETE_LIST = "_delete.txt"
BLOCK = (".github", ".git", "update")
MAX_BYTES = 300 * 1024 * 1024


def _safe(name: str) -> str:
    """zip 안 경로 → 저장소 상대 경로(정규화). 위험하면 ValueError."""
    n = name.replace("\\", "/").strip()
    p = PurePosixPath(n)
    if not n or p.is_absolute() or (len(n) > 1 and n[1] == ":") or ".." in p.parts:
        raise ValueError(f"저장소 밖을 가리키는 경로: {name}")
    parts = [x for x in p.parts if x not in ("", ".")]
    if not parts:
        raise ValueError(f"빈 경로: {name}")
    if parts[0] in BLOCK:
        raise ValueError(f"zip 으로 바꿀 수 없는 곳: {name} (.github · .git · update 는 웹에서 직접)")
    return "/".join(parts)


def _strip_root(names: list[str]) -> str:
    """zip 이 'DTMM/…'·'MOSCO/…' 처럼 폴더 하나로 싸여 있으면 그 이름(벗김). 저장소 맨 위 폴더 이름이면 안 벗김."""
    tops = {n.replace("\\", "/").split("/", 1)[0] for n in names if n.strip("/")}
    if len(tops) == 1:
        t = tops.pop()
        if t not in (".", "..") and t not in ("app", "docs", "tests", "tools", "assets", "models", "design", "fonts", "luts", "music") and \
                all("/" in n.replace("\\", "/").strip("/") or n.endswith("/") for n in names):
            return t + "/"
    return ""


def apply(zip_path: Path, root: Path) -> tuple[list[str], list[str]]:
    """검사 → (쓴 파일, 지운 파일). 검사 실패면 아무것도 안 바꾸고 ValueError."""
    root = root.resolve()
    with zipfile.ZipFile(zip_path) as z:
        infos = z.infolist()
        for i in infos:                                        # 벗기기 전에 원래 경로부터 검사(../ · 절대 경로)
            n = i.filename.replace("\\", "/")
            if PurePosixPath(n).is_absolute() or (len(n) > 1 and n[1] == ":") or ".." in PurePosixPath(n).parts:
                raise ValueError(f"저장소 밖을 가리키는 경로: {i.filename}")
        pre = _strip_root([i.filename for i in infos])
        files, dels, total = [], [], 0
        for i in infos:
            name = i.filename.replace("\\", "/")
            if pre and name.startswith(pre):
                name = name[len(pre):]
            if not name or name.endswith("/"):
                continue
            if stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError(f"링크 파일은 안 됨: {i.filename}")
            if name == DELETE_LIST:
                for line in z.read(i).decode("utf-8-sig").splitlines():
                    line = line.split("#", 1)[0].strip()
                    if line:
                        dels.append(_safe(line))
                continue
            rel = _safe(name)
            total += i.file_size
            if total > MAX_BYTES:
                raise ValueError("zip 을 풀면 너무 큼(300MB 넘음)")
            files.append((i, rel))
        for _i, rel in files:                                  # 쓰기 전에 모두 검사(저장소 안인지 한 번 더)
            if not (root / rel).resolve().is_relative_to(root):
                raise ValueError(f"저장소 밖: {rel}")
        for rel in dels:
            if not (root / rel).resolve().is_relative_to(root):
                raise ValueError(f"저장소 밖: {rel}")
        written = []
        for i, rel in files:
            out = root / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(i))
            written.append(rel)
    deleted = []
    for rel in dels:
        p = root / rel
        if p.is_file():
            p.unlink()
            deleted.append(rel)
    return written, deleted


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    zips = sorted((root / "update").glob("*.zip"))
    if not zips:
        print("update/ 에 zip 없음")
        return 0
    bad = False
    for zp in zips:
        try:
            w, d = apply(zp, root)
            print(f"적용: {zp.name} — 쓴 파일 {len(w)}개, 지운 파일 {len(d)}개")
            for x in w:
                print("  +", x)
            for x in d:
                print("  -", x)
        except (ValueError, zipfile.BadZipFile, OSError) as e:
            print(f"::error::거부: {zp.name} — {e}")
            bad = True
        zp.unlink()                                            # 적용했든 거부했든 zip 은 치움(다음 올림 때 또 걸리지 않게)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
