"""Build and open a fresh private preview, leaving existing exports alone."""
import subprocess,sys,tempfile,webbrowser
from pathlib import Path
from preview import server

root=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='tampons-preview-') as d:
        site=Path(d)/'site'
        subprocess.run([sys.executable,str(root/'project/build.py'),'--out',str(site)],check=True)
        try:s=server(site,18192)
        except OSError:s=server(site)
        with s:
            url='http://127.0.0.1:%d/'%s.server_port
            print('Local preview',url,'• Press Ctrl+C to stop',flush=True)
            webbrowser.open(url)
            try:s.serve_forever()
            except KeyboardInterrupt:pass
