import hashlib
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def load_core(tmp_path, monkeypatch):
    bundle = tmp_path/"USB ø folder"
    bundle.mkdir()
    (bundle/"portable.flag").touch()
    monkeypatch.setattr(sys,"frozen",True,raising=False)
    monkeypatch.setattr(sys,"executable",str(bundle/"SkriviTTS.exe"))
    monkeypatch.setenv("SKRIVI_TTS_DATA",str(tmp_path/"host"))
    spec=importlib.util.spec_from_file_location("portable_test_core",ROOT/"app/core.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module,bundle


def test_portable_uses_folder_and_moves_without_stale_registry(tmp_path, monkeypatch):
    core,bundle=load_core(tmp_path,monkeypatch)
    assert core.DATA==bundle/"data"
    library=core.Library()
    model={"id":"test","revision":"pinned","files":[{"path":"weights","bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest()}]}
    source=core.DATA/"models/test";source.mkdir(parents=True);(source/"weights").write_bytes(b"abc")
    library.register(model,source)
    assert library.registry['models']['test']['path']=='models/test'
    moved=tmp_path/"new drive";bundle.rename(moved)
    moved_library=core.Library(moved/'data')
    assert moved_library.ready(model)
    moved_library.registry['models']['test']['path']='C:/host/old/model'
    assert moved_library.path(model)==moved/'data/models/test'
    assert not (tmp_path/'host').exists()


def test_portable_instances_do_not_activate_installed_reader(tmp_path,monkeypatch):
    core,bundle=load_core(tmp_path,monkeypatch)
    assert core.instance_server_name(portable=False)=='SkriviTTS-reader-v1'
    assert core.instance_server_name().startswith('SkriviTTS-portable-')
    assert core.instance_server_name(bundle)!=core.instance_server_name(tmp_path/'other')


def test_native_speech_path_preserves_ascii_paths(tmp_path,monkeypatch):
    core,_=load_core(tmp_path,monkeypatch)
    assert core.native_speech_path('D:/Skrivi/data')=='D:/Skrivi/data'
