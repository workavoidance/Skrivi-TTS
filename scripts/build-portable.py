"""Package Lytt from source with existing signed engines; no model downloads."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from portable_support import build_gui, copy_file, copy_tree, digest, revision, seal

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--library',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();output=args.output.resolve()
    if output.exists(): raise FileExistsError(output)
    commit=revision(ROOT)
    models=[m for m in json.loads((ROOT/'models.json').read_text(encoding='utf-8')) if m['id'] in ('piper-talesyntese','kokoro-v1.0-onnx')]
    for model in models:
        for item in model['files']:
            source=args.library/'models'/model['id']/item['path']
            if source.stat().st_size!=item['bytes'] or digest(source)!=item['sha256']:
                raise RuntimeError('Model verification failed: '+str(source))
    gui=build_gui(ROOT,'SkriviTTS',ROOT/'app/main.py',['--paths',str(ROOT/'app'),'--collect-all','langdetect'],ROOT/'assets/skrivi-tts.ico')
    shutil.copytree(gui,output);receipts={}
    copy_tree(ROOT/'app',output/'app',receipts,ignore=('__pycache__','shootout.py'))
    for name in ('worker.py','kokoro_engine.py'):copy_file(ROOT/'engines'/name,output/'engines'/name,receipts)
    profiles=json.loads((ROOT/'docs/SIGNED_RUNTIME_ARCHIVE.json').read_text())['profiles']
    for profile in profiles.values():copy_tree(args.library/'runtimes'/profile,output/'data/runtimes'/profile,receipts)
    (output/'runtime-profiles.json').write_text(json.dumps(profiles,indent=2),encoding='utf-8')
    for model in models:
        for item in model['files']:copy_file(args.library/'models'/model['id']/item['path'],output/'data/models'/model['id']/item['path'],receipts)
    copy_tree(args.library/'models/ocr-tessdata-fast-v1',output/'data/models/ocr-tessdata-fast-v1',receipts)
    (output/'models.json').write_text(json.dumps(models,indent=2),encoding='utf-8')
    registry={'schema':1,'models':{m['id']:{'path':'models/'+m['id'],'revision':m['revision']} for m in models}}
    (output/'data/library.json').write_text(json.dumps(registry,indent=2),encoding='utf-8')
    framework=Path(__import__('os').environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319'
    (output/'native').mkdir()
    subprocess.run([str(framework/'csc.exe'),'/nologo','/target:winexe','/platform:x64',
        '/r:'+str(framework/'WPF/UIAutomationClient.dll'),'/r:'+str(framework/'WPF/UIAutomationTypes.dll'),
        '/r:'+str(framework/'WPF/WindowsBase.dll'),'/out:'+str(output/'native/Selection.exe'),str(ROOT/'native/Selection.cs')],check=True)
    for name in ('LICENSE','THIRD_PARTY_NOTICES.md'):shutil.copy2(ROOT/name,output/name)
    copy_tree(ROOT/'licenses',output/'licenses',receipts)
    copy_tree(ROOT/'app',output/'source/app',receipts,ignore=('__pycache__',))
    shutil.copy2(ROOT/'docs/SOURCES.md',output/'SOURCES.md')
    shutil.copy2(ROOT/'docs/PORTABLE.md',output/'READ-ME.md')
    seal(ROOT,output,commit,receipts,'Skrivi Lytt')

if __name__=='__main__':main()
