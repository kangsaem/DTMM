"""update/ zip 적용 시험: 쓰기 · 하위 폴더 · _delete.txt · 한 겹 감싼 폴더 벗김 · 거부(.., 절대, .github, update, 링크) ·
거부면 아무것도 안 바뀜 · main() = zip 치움 + 실패 코드.
사용: python tests/test_apply_update.py [작업폴더]"""
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import apply_update as A  # noqa: E402

W = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()).resolve()
shutil.rmtree(W, ignore_errors=True)
R = W / "repo"
(R / "app/mosco").mkdir(parents=True)
(R / "update").mkdir()
(R / "app/mosco/__init__.py").write_text('__version__ = "0.8.3"\n')
(R / "app/mosco/old.py").write_text("old\n")
(R / "README.md").write_text("readme\n")


def mk(name, entries, link=None):
    p = R / "update" / name
    with zipfile.ZipFile(p, "w") as z:
        for n, data in entries.items():
            z.writestr(n, data)
        if link:
            zi = zipfile.ZipInfo(link)
            zi.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(zi, "/etc/passwd")
    return p


# 1) 정상: 고친 파일 + 새 파일 + 지울 파일
z = mk("a.zip", {"app/mosco/__init__.py": '__version__ = "0.8.4"\n', "app/mosco/new.py": "new\n",
                 "docs/X.md": "x\n", "_delete.txt": "# 지울 것\napp/mosco/old.py\nno/such.txt\n"})
w, d = A.apply(z, R)
z.unlink()
assert (R / "app/mosco/__init__.py").read_text() == '__version__ = "0.8.4"\n'
assert (R / "app/mosco/new.py").exists() and (R / "docs/X.md").exists()
assert not (R / "app/mosco/old.py").exists() and d == ["app/mosco/old.py"], d
assert not (R / "_delete.txt").exists(), "_delete.txt 자체는 저장소에 안 들어감"
assert sorted(w) == ["app/mosco/__init__.py", "app/mosco/new.py", "docs/X.md"], w

# 2) 한 겹 폴더(DTMM/…)로 싸인 zip = 벗김
z = mk("b.zip", {"DTMM/README.md": "readme2\n", "DTMM/app/mosco/b.py": "b\n"})
A.apply(z, R)
z.unlink()
assert (R / "README.md").read_text() == "readme2\n" and (R / "app/mosco/b.py").exists()
assert not (R / "DTMM").exists()

# 3) 거부 — 아무것도 안 바뀜
before = (R / "README.md").read_text()
for name, ent, link in (
        ("c1.zip", {"README.md": "bad\n", "../evil.txt": "x"}, None),
        ("c2.zip", {"README.md": "bad\n", "/etc/evil": "x"}, None),
        ("c3.zip", {"README.md": "bad\n", ".github/workflows/build.yml": "x"}, None),
        ("c4.zip", {"README.md": "bad\n", "update/x.zip": "x"}, None),
        ("c5.zip", {"README.md": "bad\n", "_delete.txt": "../outside.txt\n"}, None),
        ("c6.zip", {"README.md": "bad\n", "_delete.txt": ".github/workflows/build.yml\n"}, None),
        ("c7.zip", {"README.md": "bad\n"}, "app/link"),
        ("c8.zip", {"README.md": "bad\n", "C:/win.txt": "x"}, None)):
    z = mk(name, ent, link)
    try:
        A.apply(z, R)
        raise AssertionError("거부 안 됨: " + name)
    except ValueError:
        pass
    assert (R / "README.md").read_text() == before, "거부면 그대로: " + name
    z.unlink()
assert not (W / "evil.txt").exists()

# 4) main(): 정상 + 거부 섞임 → 정상은 적용 · 둘 다 치움 · 코드 1 / zip 없음 = 0
mk("1ok.zip", {"docs/Y.md": "y\n"})
mk("2bad.zip", {"../z.txt": "z"})
(R / "update/note.txt").write_text("zip 아닌 건 그대로")
import contextlib  # noqa: E402
import io  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()) as buf:   # 일부러 넣은 거부 zip 의 '::error::' 가 Actions 빨간 표시로 안 남게
    rc = A.main(["", str(R)])
assert rc == 1 and "거부: 2bad.zip" in buf.getvalue()
assert (R / "docs/Y.md").exists() and not list((R / "update").glob("*.zip"))
assert (R / "update/note.txt").exists()
with contextlib.redirect_stdout(io.StringIO()):
    assert A.main(["", str(R)]) == 0
print("OK test_apply_update")
