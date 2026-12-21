"""Сборка портативной программы. В Windows необходимы NSIS и .NET Framework 4.8."""
import hashlib
import os
from pathlib import Path
import shutil
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
SRC = BASE.parent
PY = ('https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip',
      '76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0')
WV = ('https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.3351.48/microsoft.web.webview2.1.0.3351.48.nupkg',
      'ad98e9d951361e62b6edc137273ec1787242c5c28539c1a101f98a1e07d060f9')


def dependency(spec, name, tmp):
    url, digest = spec
    if os.getenv(name):
        path = Path(os.environ[name]).resolve()
    else:
        path = tmp / (name+'.zip')
        urlretrieve(url, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('Не совпала контрольная сумма ' + name)
    return ZipFile(path)


def build(tmp):
    files = tmp/'payload'
    app = files/'app'
    py = files/'python'
    app.mkdir(parents=True)
    for name in ['desktop.py','book.py','main.py','marks.py','notifications.py','schedule.py',
                 'demo.json','example.json']:
        shutil.copy2(SRC/name,app/name)
    for folder in ['tests','web']:
        shutil.copytree(SRC/folder,app/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    with dependency(PY,'PYTHON_ZIP',tmp) as zipfile:
        zipfile.extractall(py)
    (py/'python313._pth').write_text('python313.zip\n.\n../app\nimport site\n',encoding='ascii')
    shutil.copy2(BASE/'sitecustomize.py',py)
    with dependency(WV,'WEBVIEW_ZIP',tmp) as zipfile:
        for name in ['lib/net462/Microsoft.Web.WebView2.Core.dll',
                     'lib/net462/Microsoft.Web.WebView2.WinForms.dll',
                     'runtimes/win-x64/native/WebView2Loader.dll','LICENSE.txt']:
            dst = 'WebView2-LICENSE.txt' if name=='LICENSE.txt' else Path(name).name
            (files/dst).write_bytes(zipfile.read(name))
    for name in ['para.ico','Para.nsi']:
        shutil.copy2(BASE/name,tmp)
    tools = os.environ.get('WINDIR','C:\\Windows')
    compiler = os.environ.get('CSC',str(Path(tools)/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'))
    opts = ['-nologo','-codepage:65001','-target:winexe','-platform:x64','-optimize+',
            '-win32icon:para.ico','-out:payload/Window.exe','-r:System.Windows.Forms.dll','-r:System.Drawing.dll',
            '-r:payload/Microsoft.Web.WebView2.Core.dll','-r:payload/Microsoft.Web.WebView2.WinForms.dll']
    run([compiler,*opts,str(BASE/'Window.cs')],cwd=tmp,check=True)
    nsis = os.environ.get('MAKENSIS') or shutil.which('makensis') or str(
      Path(os.environ.get('ProgramFiles(x86)','C:\\Program Files (x86)'))/'NSIS/makensis.exe')
    run([nsis,'/V2' if sys.platform=='win32' else '-V2','Para.nsi'],cwd=tmp,check=True)
    shutil.copy2(tmp/'Para.exe',SRC/'Para.exe')


if __name__=='__main__':
    with TemporaryDirectory() as d:
        build(Path(d))
    print(SRC/'Para.exe')
