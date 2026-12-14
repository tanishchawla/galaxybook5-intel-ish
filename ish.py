#!/usr/bin/env python3
"""Samsung 960QHA ISH firmware helper. Supply your own Samsung extension file."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess

FW = Path('/usr/lib/firmware/intel/ish/ish_lnlm_053dca6a.bin')
CONF = Path('/etc/dracut.conf.d/samsung-ish.conf')
CONFIG = f'install_items+=" {FW} "\n'.encode()
MARK = Path('/var/lib/galaxybook-ish/installed-v1')
DIGEST = '61ee9235b76f7dc7637ef783c50b4c6ee7c79cfc6a08c10a2f7ce3fccfdb5f82'

def check(data):
    if len(data) != 719360 or hashlib.sha256(data).hexdigest() != DIGEST:
        raise SystemExit('Unexpected file. Use the Samsung ISH Extension image for 960QHA.')
    print('Samsung extension image matches the reference export.')

def create(path, data):
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)
    path.chmod(0o644)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['check', 'install', 'status', 'remove'])
    p.add_argument('image', nargs='?', type=Path)
    a = p.parse_args()
    if a.action in ('check', 'install'):
        if not a.image or not a.image.is_file():
            p.error('Provide a regular firmware file.')
        image = a.image.read_bytes()
        check(image)
        if a.action == 'check':
            return
    elif a.image:
        p.error('No image expected.')
    if a.action == 'status':
        print('Driver configuration matches:', CONF.is_file() and CONF.read_bytes() == CONFIG)
        print('Managed by this helper:', MARK.exists())
        check(FW.read_bytes())
        return
    if os.geteuid():
        p.error('Use sudo for install or remove.')
    dmi = Path('/sys/class/dmi/id')
    if (dmi/'product_name').read_text().strip() != '960QHA' or 'SAMSUNG' not in (dmi/'sys_vendor').read_text().upper():
        p.error('Only Samsung 960QHA is supported.')
    os.umask(0o022)
    if a.action == 'install':
        for path in [CONF, MARK, FW, Path(str(FW)+'.xz'), Path(str(FW)+'.zst'), Path(str(FW)+'.gz')]:
            if os.path.lexists(path):
                p.error(f'Existing file, stopping at {path}')
        created = []
        try:
            for path, data in [(FW, image), (CONF, CONFIG), (MARK, DIGEST.encode())]:
                create(path, data)
                created.append(path)
            subprocess.run(['restorecon', *created], check=True)
        except BaseException:
            for path in reversed(created):
                path.unlink()
            raise
    else:
        if any(x.is_symlink() or not x.is_file() for x in (MARK, CONF, FW)):
            p.error('Missing or unmanaged files. No removal.')
        if MARK.read_bytes() != DIGEST.encode() or CONF.read_bytes() != CONFIG:
            p.error('Changed configuration. No removal.')
        check(FW.read_bytes())
        for path in (CONF, FW, MARK):
            path.unlink()
    if subprocess.run(['dracut', '--force', '--kver', os.uname().release]).returncode:
        raise SystemExit('Files changed. Repair dracut and rebuild before rebooting.')
    print('Running kernel initramfs rebuilt. Verify with lsinitrd before rebooting.')

if __name__ == '__main__':
    main()
