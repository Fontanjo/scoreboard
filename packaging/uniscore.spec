# PyInstaller spec: a self-contained folder (starts fast, also on slow PCs).
#   pyinstaller packaging/uniscore.spec --noconfirm
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "packaging", "run_uniscore.py")],
    pathex=[os.path.join(ROOT, "src")],
    datas=[(os.path.join(ROOT, "src", "uniscore", "assets", "horn.wav"), "uniscore/assets")],
    excludes=["tkinter", "unittest", "pydoc", "doctest", "sqlite3", "bz2", "lzma",
              "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf",
              "PySide6.QtOpenGL", "PySide6.QtTest", "PySide6.QtDBus"],
    noarchive=False,
)

# Qt parts a widget application never loads: drop them to keep the folder small.
DROP = ("opengl32sw", "qt6pdf", "qt6network", "qt6qml", "qt6quick", "qt6opengl", "qt6dbus",
        "d3dcompiler", "qt6virtualkeyboard", "translations", "qtwebengine",
        "platforms\\qminimal", "platforms\\qoffscreen", "platforms\\qdirect2d",
        "tls\\", "networkinformation", "generic\\", "platforminputcontexts", "qpdf", "qtga",
        "qtiff", "qwbmp", "qicns")


def keep(entry):
    name = entry[0].lower().replace("/", "\\")
    return not any(part in name for part in DROP)


a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="UniScore",
    icon=os.path.join(ROOT, "packaging", "uniscore.ico"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="UniScore", upx=False)
