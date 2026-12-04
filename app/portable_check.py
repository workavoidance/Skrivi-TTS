"""Explicit synthetic speech/OCR check of a moved portable bundle."""
import argparse
import json
import subprocess
import threading
import wave
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--portable-check", type=Path, required=True)
    args = parser.parse_args()
    try:
        from core import PORTABLE_BUILD, ROOT, DATA, Library, catalog, defaults, runtime_executable, ocr_assets, write_json
        from client import Client
        from reader_core import load_preferences
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QImage, QPainter, QFont, QColor
        from PySide6.QtCore import QBuffer, QIODevice
        assert PORTABLE_BUILD and DATA == ROOT/"data"
        app = QApplication([])
        library = Library()
        output = args.portable_check.parent
        voices = []
        for model in catalog():
            if model['id'] not in ('piper-talesyntese','kokoro-v1.0-onnx'): continue
            assert library.ready(model), model['id']
            assert library.path(model).is_relative_to(DATA)
            library.register(model, library.path(model))
            worker = Client()
            try:
                for repeat in range(2):
                    target = output/(model['id']+str(repeat)+'.wav')
                    text = 'This is a short reading test on a Windows computer.' if model['engine']=='kokoro' else 'Dette er en kort norsk tekst som blir lest opp.'
                    events = []
                    request = dict(model=model, assets=str(library.path(model)), settings=defaults(model['engine']),
                                   text=text, output=str(target), voices=str(DATA/'voices'))
                    result = worker.generate(request, threading.Event(), events.append)
                    with wave.open(str(target)) as audio:
                        assert audio.getnframes()>0 and audio.getnchannels()==1
                        rate = audio.getframerate()
                        assert rate == (24000 if model['engine']=='kokoro' else 22050)
                    voices.append(dict(model=model['id'],repeat=repeat,sample_rate=rate,events=events))
            finally: worker.stop()
        image = QImage(1200,180,QImage.Format.Format_RGB32)
        image.fill(QColor('white'))
        painter = QPainter(image);painter.setPen(QColor('black'));painter.setFont(QFont('Arial',30))
        painter.drawText(30,95,'This is a portable reading test.');painter.end()
        buffer = QBuffer();buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG')
        response = subprocess.run([str(runtime_executable('tesseract-5.5.2-v2','OCRWorker.exe')),str(ocr_assets()),'6'],
                                  input=bytes(buffer.data()),capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
        assert response.returncode==0, response.stderr.decode(errors='replace')
        recognized = json.loads(response.stdout)['text']
        assert 'portable reading test' in recognized.lower(), recognized
        preferences = load_preferences();write_json(DATA/'reader-settings.json',preferences)
        report = dict(ok=True,data=str(DATA),voices=voices,ocr=recognized,gui=True)
        app.quit()
    except Exception as error: report=dict(ok=False,error=str(error))
    args.portable_check.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
