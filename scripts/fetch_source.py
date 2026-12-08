#!/usr/bin/env python3
"""Restaura os arquivos fixados, sem alterar o manifesto ou substituir divergências."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT/'sources'
    manifest = json.loads((folder/'manifest.json').read_text())
    pending = []
    for name, digest in manifest['files'].items():
        if Path(name).name != name:
            raise ValueError('Nome inseguro')
        path = folder/name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f'Arquivo local divergente, preservado: {name}')
            continue
        url = f'https://raw.githubusercontent.com/bibliacatolica/biblia/{manifest["commit"]}/{name}'
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Hash remoto divergente: {name}')
        pending.append((path,raw))
    for path,raw in pending:
        # Criação exclusiva evita sobrescrever arquivos criados durante o download.
        with path.open('xb') as f:
            f.write(raw)
    print(f'{len(pending)} arquivo(s) restaurado(s); hashes conferidos.')


if __name__ == '__main__':
    main()
