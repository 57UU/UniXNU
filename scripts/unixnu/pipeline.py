"""One-command packaging of a device: dependencies, patches, build steps, outputs and a manifest.

Every value comes from the device repository's board.toml ([package] and the sections the build steps
already read), the profiles and the local build inputs. Nothing here names a device.
"""
import json
import os
from pathlib import Path
import sys

from . import payload
from .config import active_page_size
from .util import Error, expand, git, log, run, sha256_file

MAX_COMMAND_LINE = 1000


def outputs(ctx):
    kernel = getattr(ctx.args, 'kernel', None)
    return {'boot.img': ctx.work / 'boot/boot.img', 'payload.img': payload.paths(ctx)[1],
            'kernel.macho': expand(kernel) if kernel else ctx.work / 'kernel/kernel.macho'}


def device_packager(ctx):
    """A format 2 board may supply a finalizer for its own UEFI boot chain."""
    spec = ctx.board.get('package', {})
    entry = spec.get('packager')
    if entry is None:
        return None
    if ctx.schema_version != 2 or not isinstance(entry, str) or not entry.startswith('device:scripts/'):
        raise Error('[package] packager must name a device:scripts/*.py file on a format 2 board')
    path = (ctx.device / entry.removeprefix('device:')).resolve()
    if not path.is_relative_to(ctx.device.resolve() / 'scripts') or path.suffix != '.py' or not path.is_file():
        raise Error(f'missing or invalid device packager: {entry}')
    profile = ctx.work.parent.name
    if spec.get('defconfig', {}).get(profile) != ctx.config_name:
        raise Error(f'the device packager has no [package.defconfig] entry for {profile}')
    if spec.get('fixed_page_size') is True:
        expected = ctx.board.get('arch', {}).get('page_size')
        if expected not in (4096, 16384) or active_page_size(ctx) != expected:
            raise Error('selected CPU page size disagrees with the device [arch] page_size')
    fixed = spec.get('fixed_gpu_backend')
    if fixed is not None:
        backend = getattr(ctx.args, 'gpu_backend', None) or os.environ.get('UNIXNU_GPU_BACKEND') or fixed
        if fixed not in ('native', 'm2v') or backend != fixed:
            raise Error(f'the device requires GPU backend {fixed}')
    return path


def pack_device(ctx, script, edk2):
    """A failed or partially updated volume cannot be used by a later bootimg."""
    payload.require_complete(ctx)
    payload.begin_build(ctx)
    files = outputs(ctx)
    files['boot.img'].unlink(missing_ok=True)
    env = dict(os.environ, UNIXNU_EDK2=str(edk2), JOBS=str(ctx.jobs), TARGET=ctx.args.target)
    clang = ctx.option('clang_bin', 'CLANG_BIN')
    if clang:
        env['CLANG_BIN'] = str(clang) + '/'
    run([sys.executable, script, '--work', ctx.work], cwd=ctx.device, env=env,
        log_file=ctx.logs / 'device-packager.log')
    if any(not path.is_file() or not path.stat().st_size for path in files.values()):
        raise Error('device packager left missing or empty outputs')
    report = json.loads(payload.paths(ctx)[2].read_text())
    if (report.get('payload_sha256') != sha256_file(files['payload.img']) or
            report.get('kernel_sha256') != sha256_file(files['kernel.macho'])):
        raise Error('device packager outputs differ from payload.json')
    payload.finish_build(ctx)


def command_line(ctx):
    """The kernel command line the payload carries, from payload.json written by the payload step."""
    report = payload.paths(ctx)[2]
    if not report.is_file():
        raise Error(f'{report} missing: the payload step did not run')
    return json.loads(report.read_text())['kernel_args']


def write_manifest(ctx, modules, patch_order, files):
    revisions = {}
    for (kind, name), module in sorted(modules.items()):
        revision = module.commit
        if module.path and not revision:
            try:
                revision = git(module.path, 'rev-parse', 'HEAD').strip()
            except Error:
                revision = None
        revisions[f'{kind}:{name}'] = revision
    manifest = {'device': ctx.name, 'os_profile': ctx.work.parent.name, 'configuration': ctx.config_name,
                'revisions': revisions, 'patches': [str(path) for path in patch_order],
                'kernel_command_line': command_line(ctx),
                'kernel_command_line_bytes': len(command_line(ctx)),
                'outputs': {name: {'bytes': path.stat().st_size, 'sha256': sha256_file(path)} for name, path in files.items()}}
    runtime = ctx.work / 'runtime/inputs.json'
    if runtime.is_file():
        inputs = json.loads(runtime.read_text())
        manifest['runtime'] = {'data_volume_uuid': inputs['data_volume_uuid'],
                               'inputs': {key: value['sha256'] for key, value in inputs['inputs'].items()}}
    target = ctx.work / 'package.manifest.json'
    target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    return target


def verify(ctx, files, manifest):
    recorded = json.loads(manifest.read_text())
    for name, path in files.items():
        if not path.is_file():
            raise Error(f'output missing: {name} ({path})')
        if sha256_file(path) != recorded['outputs'][name]['sha256']:
            raise Error(f'{name} differs from the manifest')
    length = len(command_line(ctx))
    if length >= MAX_COMMAND_LINE:
        raise Error(f'kernel command line is {length} bytes; the limit is {MAX_COMMAND_LINE - 1}')
    partition = ctx.board.get('package', {}).get('boot_partition_bytes')
    size = files['boot.img'].stat().st_size
    if partition and size > partition:
        raise Error(f'boot.img is {size} bytes; the boot partition holds {partition}')
    for name, path in files.items():
        log(f'{name}: {path.stat().st_size} bytes sha256 {sha256_file(path)}')
