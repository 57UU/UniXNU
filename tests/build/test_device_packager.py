"""Format 2 release hooks must leave the standard Mu-Silicium path unchanged."""
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from unixnu import cli, ipsw, payload, pipeline
from unixnu.util import Error, sha256_file


class BoardReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.device = Path(tmp.name) / 'device'
        self.work = Path(tmp.name) / 'out/testos/phone'
        self.script = self.device / 'scripts/finish.py'
        self.script.parent.mkdir(parents=True)
        self.script.write_text('raise SystemExit("should not run")')
        self.spec = {'packager': 'device:scripts/finish.py', 'defconfig': {'testos': 'phone_defconfig'}}
        self.ctx = SimpleNamespace(
            board={'package': self.spec}, schema_version=2, work=self.work, device=self.device,
            logs=self.work / 'logs', config_path=self.work / '.config', config_name='phone_defconfig',
            config={}, args=SimpleNamespace(kernel=None, target='DEBUG', no_deps=True, check=False),
            jobs=1, option=lambda *args: None, refuse_example=lambda: None, soc=None,
            need_config=lambda: {}, name='phone')
        (self.work / 'kernel').mkdir(parents=True)
        (self.work / 'payload').mkdir()
        self.files = pipeline.outputs(self.ctx)
        self.files['kernel.macho'].write_bytes(b'kernel')
        self.files['payload.img'].write_bytes(b'payload')
        self.report = payload.paths(self.ctx)[2]
        self.report.write_text(json.dumps(dict(
            kernel_sha256=sha256_file(self.files['kernel.macho']),
            payload_sha256=sha256_file(self.files['payload.img']), kernel_args='ok=1')))

    def test_fixed_device_profile_is_checked_before_invalidating_a_release(self):
        manifest = self.work / 'package.manifest.json'
        manifest.write_text('previous')
        self.spec.update(fixed_page_size=True, fixed_gpu_backend='native')
        self.ctx.board['arch'] = {'page_size': 16384}
        self.ctx.config['XNU_ARM64_16K_PAGES'] = 0
        with self.assertRaisesRegex(Error, 'CPU page size'):
            cli.cmd_release(self.ctx)
        self.ctx.config['XNU_ARM64_16K_PAGES'] = 1
        with patch.dict(os.environ, UNIXNU_GPU_BACKEND='m2v'):
            with self.assertRaisesRegex(Error, 'GPU backend'):
                cli.cmd_release(self.ctx)
            self.ctx.args.gpu_backend = 'native'
            self.assertEqual(pipeline.device_packager(self.ctx), self.script)
        self.assertEqual(manifest.read_text(), 'previous')

    def test_template_selects_board_granule_only_when_required(self):
        root = Path(__file__).resolve().parents[2]
        script = self.device / 'scripts/package.sh'
        script.write_bytes((root / 'templates/package.sh').read_bytes())
        profile = self.device / 'board.toml'
        base = '[board]\nos_profile="ipados-17.7.11-21H461"\n[arch]\npage_size=16384\n[package]\n'
        def run(*args):
            return subprocess.run(['bash', script, '--unixnu', root, '--dry-run', *args],
                                  env={**os.environ, 'UNIXNU_GPU_BACKEND': 'native'},
                                  text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        profile.write_text(base)
        self.assertIn('4k (4096 bytes)', run().stdout)
        self.assertNotEqual(run('--page-size=16k').returncode, 0)
        profile.write_text(base + 'fixed_page_size=true\nfixed_gpu_backend="native"\n')
        for opts in ([], ['--page-size=16k'], ['--os', '17', '--page-size', '16384']):
            result = run(*opts)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('16k (16384 bytes)', result.stdout)
        self.assertIn('requires --page-size 16k', run('--page-size', '4096').stderr)
        self.assertIn('requires --gpu-backend native', run('--gpu-backend=m2v').stderr)

    def test_device_local_and_pinned_to_profile(self):
        self.assertEqual(pipeline.device_packager(self.ctx), self.script)
        other = self.device / 'other.py'
        other.touch()
        (self.device / 'scripts/link.py').symlink_to(other)
        for invalid in ('scripts/finish.py', 'device:scripts/../other.py', 'device:scripts/link.py',
                        'device:scripts/missing.py', '/tmp/accidental.py', True):
            with self.subTest(entry=invalid), self.assertRaises(Error):
                self.spec['packager'] = invalid
                pipeline.device_packager(self.ctx)
        self.spec['packager'] = 'device:scripts/finish.py'
        self.spec['defconfig'].clear()
        with self.assertRaises(Error):
            pipeline.device_packager(self.ctx)

    def test_disallowed_or_partial_build_blocks_the_payload(self):
        with patch.object(pipeline, 'run'):
            with self.assertRaisesRegex(Error, 'missing or empty'):
                pipeline.pack_device(self.ctx, self.script, '/edk2')
        with self.assertRaises(Error):
            payload.require_complete(self.ctx)
        self.assertFalse(self.files['boot.img'].exists())

    def test_device_report_must_describe_the_finished_volume(self):
        self.files['boot.img'].parent.mkdir()

        def finish(*args, **kwargs):
            self.files['boot.img'].write_bytes(b'boot')
            self.files['payload.img'].write_bytes(b'changed')

        with patch.object(pipeline, 'run', side_effect=finish), self.assertRaisesRegex(Error, 'differ'):
            pipeline.pack_device(self.ctx, self.script, '/edk2')
        with self.assertRaises(Error):
            payload.require_complete(self.ctx)

    def test_original_release_keeps_firmware_step(self):
        self.spec.pop('packager')
        self.run_release(['kernel', 'package', 'firmware', 'payload'], False)

    def test_external_kernel_used_verbatim_and_recorded(self):
        self.ctx.args.kernel = str(self.device / 'external.macho')
        Path(self.ctx.args.kernel).write_bytes(b'external')
        self.assertEqual(pipeline.outputs(self.ctx)['kernel.macho'], Path(self.ctx.args.kernel))
        self.run_release(['package', 'payload'], True)

    def test_preflight_does_not_publish_or_remove_images(self):
        self.ctx.args.check = True
        self.run_release([], True)
        self.assertTrue(self.files['payload.img'].is_file())

    def test_failed_verification_removes_stale_manifest(self):
        manifest = self.work / 'package.manifest.json'
        manifest.touch()
        self.files['boot.img'].parent.mkdir()
        self.files['boot.img'].write_bytes(b'boot')
        self.spec['boot_partition_bytes'] = 2
        with self.assertRaisesRegex(Error, 'partition holds'):
            self.run_release(['kernel', 'package', 'payload'], True)
        self.assertFalse(manifest.exists())

    def run_release(self, expected_steps, custom):
        def build(ctx):
            self.files['boot.img'].parent.mkdir(exist_ok=True)
            self.files['boot.img'].write_bytes(b'boot')

        with (patch.object(cli, 'cmd_defconfig'), patch.object(cli.feeds, 'resolve', return_value={}),
              patch.object(cli.patches, 'plan', return_value=[]), patch.object(cli, 'cmd_build', side_effect=build),
              patch.object(cli.package, 'edk2_dir', return_value='/edk2'),
              patch.object(cli, 'cmd_bootimg') as mu, patch.object(pipeline, 'pack_device') as device):
            cli.cmd_release(self.ctx)
            if expected_steps:
                self.assertEqual(self.ctx.args.steps, expected_steps)
            self.assertEqual(mu.called, bool(expected_steps) and not custom)
            self.assertEqual(device.called, bool(expected_steps) and custom)

    def test_block_data_is_opt_in_and_checks_uuid_and_windows(self):
        self.ctx.config = {'XNU_OWNER_DATA_MOUNT': True}
        self.ctx.board['payload'] = {}
        with self.assertRaisesRegex(Error, 'requires --data-ramdisk'):
            payload.check_data_input(self.ctx, None)
        self.ctx.board['payload']['data_provider'] = 'block'
        with self.assertRaisesRegex(Error, 'windows'):
            payload.check_data_input(self.ctx, None)
        self.ctx.board['userdata'] = {'windows': [{'name': 'OS'}]}
        with self.assertRaisesRegex(Error, 'UUID'):
            payload.check_data_input(self.ctx, None)
        self.ctx.config['XNU_OWNER_DATA_VOLUME_UUID'] = 'test-volume'
        payload.check_data_input(self.ctx, None)
        self.ctx.config['XNU_NATIVE_RAM_BLOCK'] = True
        with self.assertRaisesRegex(Error, 'RamBlock'):
            payload.check_data_input(self.ctx, None)

    def test_software_display_fallback_leaves_profile_unchanged(self):
        board = {'payload': {'text_fixups': ['profile'], 'software_display_fixups': ['software']}}
        sw = payload.display_config(board, owner_graphics=False)
        self.assertEqual(sw['payload']['text_fixups'], ['profile', 'software'])
        self.assertIs(payload.display_config(board, owner_graphics=True), board)
        self.assertEqual(board['payload']['text_fixups'], ['profile'])
        board['payload']['software_display_fixups'] = 'bad'
        with self.assertRaises(Error):
            payload.display_config(board, owner_graphics=False)

    def test_original_trust_modules_are_ordered_and_pinned(self):
        names = ['StaticTrustCache', 'Cryptex1,SystemTrustCache']
        members = {name: name.encode() for name in names}
        source = SimpleNamespace(
            identity={'Manifest': {k: {'Digest': hashlib.sha384(v).digest()} for k, v in members.items()}},
            read=members.get, info=lambda key: (key, len(members[key]), 0), zip=io.BytesIO(), stream=io.BytesIO())
        expected = struct.pack('<3I', 2, 12, 12 + len(members[names[0]])) + b''.join(members.values())
        pin = [hashlib.sha256(expected).hexdigest()]
        with patch.object(ipsw, 'Ipsw', return_value=source), patch.object(ipsw, 'im4p_payload', side_effect=bytes):
            self.assertEqual(payload.ipsw_trust_bundle(self.ctx, names, pin).read_bytes(), expected)
            with self.assertRaisesRegex(Error, 'differs from trust_cache_sha256'):
                payload.ipsw_trust_bundle(self.ctx, names[::-1], pin)
            members[names[1]] = b'wrong'
            with self.assertRaisesRegex(Error, 'IPSW manifest'):
                payload.ipsw_trust_bundle(self.ctx, names, pin)
            with self.assertRaisesRegex(Error, 'pin'):
                payload.ipsw_trust_bundle(self.ctx, names, [])


if __name__ == '__main__':
    unittest.main()
