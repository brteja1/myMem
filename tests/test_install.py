"""R8/O3 filesystem packaging checks; no catalog mathematics is asserted."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.destination = self.base / 'agent skills'

    def make(self, target, *options, env=None):
        return subprocess.run(['make', target, 'SKILLS_DIR=' + str(self.destination),
                               'PYTHON=' + sys.executable, *options], cwd=ROOT, env=env,
                              capture_output=True, text=True)

    def test_make_install_refresh_and_uninstall_preserve_external_data(self):
        """R8/O3: lifecycle works with spaces; only the bundled skill is removed."""
        self.destination.mkdir()
        sibling = self.destination / 'other-skill'
        sibling.mkdir()
        sentinel = sibling / 'SKILL.md'
        sentinel.write_text('Other skill')
        # Config and KB data remain outside the installation, as required by R8.
        kb = self.base / 'research'
        kb.mkdir()
        note = kb / 'note.md'
        note.write_text('Keep my research')
        config = self.base / 'config.json'
        config.write_text(json.dumps({'kb': str(kb)}))
        result = self.make('install')
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.destination / 'mymem'
        (target / 'SKILL.md').write_text('Old skill')
        pinned = target / 'runtime/deps/ONTFS/ontfs/__init__.py'
        before = pinned.read_bytes()
        result = self.make('install')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((target / 'SKILL.md').read_bytes(),
                         (ROOT / 'skills/mymem/SKILL.md').read_bytes())
        self.assertEqual(pinned.read_bytes(), before)
        cli = subprocess.run([sys.executable, str(target / 'scripts/kb'), '--help'],
                             cwd=self.base, capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn('capture', cli.stdout)
        for _ in range(2):
            result = self.make('uninstall')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(target.exists())
        self.assertEqual(sentinel.read_text(), 'Other skill')
        self.assertEqual(note.read_text(), 'Keep my research')
        self.assertEqual(json.loads(config.read_text()), {'kb': str(kb)})

    def test_uninstall_refuses_unrecognized_directory_and_symlink(self):
        """R8/O3: removal refuses unrelated directories and followed targets."""
        target = self.destination / 'mymem'
        target.mkdir(parents=True)
        sentinel = target / 'keep.txt'
        sentinel.write_text('Keep')
        result = self.make('uninstall')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unrecognized', result.stderr)
        self.assertEqual(sentinel.read_text(), 'Keep')
        target.rename(self.base / 'external')
        target.symlink_to(self.base / 'external', target_is_directory=True)
        result = self.make('uninstall')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('symbolic link', result.stderr)
        self.assertTrue(target.is_symlink())
        self.assertEqual((self.base / 'external/keep.txt').read_text(), 'Keep')

    def test_uninstall_exports_before_removal(self):
        """R8/R11 and O1/O3: failed backups preserve the bundle, successful ones outlive it."""
        result = self.make('install')
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.destination / 'mymem'
        env = dict(os.environ, MYKB_CONFIG=str(self.base / 'config.json'))
        archive = self.base / 'my research.zip'
        result = self.make('uninstall', 'EXPORT=' + str(archive), env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(target.is_dir())
        self.assertFalse(archive.exists())
        launcher = [sys.executable, str(target / 'scripts/kb')]
        kb = self.base / 'kb'
        subprocess.run(launcher + ['init', str(kb)], env=env, check=True, capture_output=True)
        subprocess.run(launcher + ['capture', '--title', 'Research', '--source', 'test'],
                       input=b'Backup this note', env=env, check=True, capture_output=True)
        inside = target / 'lost.zip'
        result = self.make('uninstall', 'EXPORT=' + str(inside), env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(target.is_dir())
        self.assertFalse(inside.exists())
        result = self.make('uninstall', 'EXPORT=' + str(archive), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(target.exists())
        note, = (kb / 'notes').glob('*.md')
        with ZipFile(archive) as backup:
            self.assertEqual(backup.read('notes/' + note.name), b'Backup this note')


if __name__ == '__main__':
    unittest.main()
