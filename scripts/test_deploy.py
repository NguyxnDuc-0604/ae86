"""Exercise deployment failure handling with a fake Docker CLI; no real server required."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('deploy.sh').resolve()
NEW = 'sha-' + 'a' * 40
OLD = 'sha-' + 'b' * 40
BASH = os.environ.get('BASH_EXE') or shutil.which('bash')


def shell_path(path):
    path = Path(path).resolve()
    if os.name == 'nt':
        return '/' + path.drive[0].lower() + path.as_posix()[2:]
    return str(path)


@unittest.skipUnless(BASH, 'Bash required')
class DeploymentTests(unittest.TestCase):
    def run_deployment(self, scenario, previous=True):
        with tempfile.TemporaryDirectory(prefix='museum-deploy-test-') as temp:
            root = Path(temp)
            (root / '.env.production').write_text('ADMIN_PASSWORD=test-only\n')
            (root / 'docker-compose.prod.yml').write_text('services: {}\n')
            marker = root / '.deployed-image-tag'
            if previous:
                marker.write_text(OLD + '\n')
            cli = root / 'bin'
            cli.mkdir()
            docker = cli / 'docker'
            docker.write_text('''#!/usr/bin/env bash
set -eu
printf '%s %s\\n' "$IMAGE_TAG" "$*" >> "$DEPLOY_TEST_LOG"
command_name=''
for argument in "$@"; do
  case "$argument" in config|pull|up|ps) command_name="$argument";; esac
done
if [[ "$DEPLOY_TEST_CASE" == pull-fails && "$command_name" == pull ]]; then exit 11; fi
if [[ "$DEPLOY_TEST_CASE" == startup-fails && "$command_name" == up && "$IMAGE_TAG" == "$DEPLOY_TEST_NEW" ]]; then exit 12; fi
''', encoding='utf-8', newline='\n')
            docker.chmod(0o755)
            log = root / 'docker.log'
            env = dict(os.environ, DEPLOY_TEST_LOG=shell_path(log),
                       DEPLOY_TEST_CASE=scenario, DEPLOY_TEST_NEW=NEW)
            result = subprocess.run([BASH, '-c', 'export PATH="$1:$PATH"; bash "$2" "$3" localtest "$4"',
                '--', shell_path(cli), shell_path(SCRIPT), shell_path(root), NEW],
                env=env, capture_output=True, text=True, timeout=15)
            return result, marker.read_text().strip() if marker.exists() else None, log.read_text()

    def test_success_records_healthy_tag(self):
        result, tag, log = self.run_deployment('success')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tag, NEW)
        self.assertNotIn(OLD, log)

    def test_pull_failure_does_not_restart_or_rollback(self):
        result, tag, log = self.run_deployment('pull-fails')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(tag, OLD)
        self.assertNotIn(' up ', log)
        self.assertNotIn(OLD, log)

    def test_unhealthy_update_restores_last_healthy_tag(self):
        result, tag, log = self.run_deployment('startup-fails')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(tag, OLD)
        self.assertIn(NEW + ' compose', log)
        self.assertIn(OLD + ' compose', log)
        self.assertIn('Restoring last healthy images', result.stderr)

    def test_first_deployment_failure_has_no_rollback(self):
        result, tag, log = self.run_deployment('startup-fails', previous=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIsNone(tag)
        self.assertNotIn(OLD, log)
        self.assertIn('No previously healthy deployment', result.stderr)


if __name__ == '__main__':
    unittest.main()
