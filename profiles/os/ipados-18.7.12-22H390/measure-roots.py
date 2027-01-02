#!/usr/bin/env python3
"""Measure the two J171AP raw APFS images without mounting or creating userdata."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import tomllib
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
from unixnu.cli import parser
from unixnu.config import Context
from unixnu.ipsw import Ipsw
from unixnu.util import Error, sha256_file


def measure(path, size):
    with path.open('rb') as handle:
        magic, block, count = struct.unpack_from('<4sIQ', handle.read(48), 32)
    if magic != b'NXSB' or block != 4096 or block * count != size or path.stat().st_size != size:
        raise Error(f'{path.name}: unexpected raw APFS container geometry')
    output = subprocess.check_output(['apfsutil', str(path)], text=True)
    volumes = re.findall(r'^Volume [0-9]+ ([0-9a-fA-F-]{36})$', output, re.MULTILINE)
    if len(volumes) != 1:
        raise Error(f'{path.name}: expected one APFS volume, got {len(volumes)}')
    return str(uuid.UUID(volumes[0])).upper(), sha256_file(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('-D', '--device', type=Path, required=True)
    cli.add_argument('--record', action='store_true', help='record both measurements in the OS profile')
    args = cli.parse_args()
    ctx = Context(parser().parse_args(['ipsw', 'info', '-D', str(args.device), '--os', HERE.name]))
    archive = Ipsw(ctx)
    values = {}
    try:
        for name, component, size_field in [('os', 'OS', 'OSDiskImageSize'),
                                             ('systemos', 'Cryptex1,SystemOS', 'Cryptex1,SystemOSSize')]:
            # Check the extracted archive independently of the cache sidecar.
            encrypted = archive.extract(component)
            if sha256_file(encrypted) != archive.config['sha256'][encrypted.name]:
                raise Error(f'{encrypted.name}: wrong archive digest')
            path = archive.disk_image(component)
            size = int(archive.identity['Info'][size_field]) << 20
            volume, digest = measure(path, size)
            values[name + '_volume_uuid'] = volume
            values[name + '_image_sha256'] = digest
    finally:
        archive.zip.close()
        archive.stream.close()
    if values['os_volume_uuid'] == values['systemos_volume_uuid']:
        raise Error('OS and SystemOS resolved to the same volume')
    profile = HERE / 'profile.toml'
    original = profile.read_text()
    root = tomllib.loads(original)['root']
    if root and root != values:
        raise Error('measured images differ from recorded root pins')
    lines = ''.join(f'{key} = "{value}"\n' for key, value in values.items())
    print(lines, end='')
    if args.record and not root:
        updated = original.replace('[root]\n', '[root]\n' + lines)
        if tomllib.loads(updated)['root'] != values:
            raise Error('profile update failed')
        with tempfile.NamedTemporaryFile('w', dir=HERE, delete=False) as tmp:
            tmp.write(updated)
        os.chmod(tmp.name, profile.stat().st_mode & 0o777)
        os.replace(tmp.name, profile)


if __name__ == '__main__':
    try:
        main()
    except (Error, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
