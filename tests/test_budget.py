"""Prevent paid provider dispatch and manifest regressions in the budget profile."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
import gcp
import learning


class BudgetTests(unittest.TestCase):
    def test_local_vectors_are_normalized_and_never_call_model(self):
        with patch.dict(os.environ, {'EMBEDDING_PROVIDER': 'local'}), patch.object(gcp, 'client') as client:
            vector = json.loads(gcp.embedding('Explain GKE Kubernetes architecture'))
            self.assertEqual(vector, json.loads(gcp.embedding('Explain GKE Kubernetes architecture', query=True)))
            self.assertEqual(len(vector), 768)
            self.assertAlmostEqual(sum(v*v for v in vector), 1)
            self.assertTrue(all(math.isfinite(v) for v in vector))
            self.assertEqual(json.loads(gcp.embedding('')), [0]*768)
            client.assert_not_called()

    def test_gemini_requires_explicit_free_tier_confirmation(self):
        gcp.client.cache_clear()
        with patch.dict(os.environ, {'AI_PROVIDER': 'gemini-api', 'GEMINI_FREE_TIER_CONFIRMED': '0'}):
            with self.assertRaisesRegex(RuntimeError, 'Free tier'):
                gcp.client()
        gcp.client.cache_clear()
        with patch.dict(os.environ, {'AI_PROVIDER': 'gemini-api', 'GEMINI_FREE_TIER_CONFIRMED': '1',
                                    'GEMINI_API_KEY': 'fake-key-for-mocked-test'}), patch('google.genai.Client') as factory:
            gcp.client()
            self.assertIs(factory.call_args.kwargs['vertexai'], False)
            self.assertEqual(factory.call_args.kwargs['http_options'].retry_options.attempts, 1)
        gcp.client.cache_clear()

    def test_gemini_routes_to_developer_api_and_keeps_grounding(self):
        from types import SimpleNamespace
        chunk = learning.seed_for('Artificial Intelligence')[0]
        response = SimpleNamespace(text=json.dumps({'evidence': [{'id': chunk['id'], 'quote': chunk['excerpt']}]}))
        with patch.dict(os.environ, {'AI_PROVIDER': 'gemini-api', 'GEMINI_MODEL': 'test-free-model'}), \
             patch.object(gcp, 'client') as client, patch.object(learning, 'MODE', 'gemini-api'), \
             patch.object(learning, 'retrieve', return_value=[chunk]):
            client.return_value.models.generate_content.return_value = response
            result = learning.tutor('Artificial Intelligence', chunk['title'])
            self.assertTrue(result['grounded'])
            self.assertEqual(result['references'][0]['id'], chunk['id'])
            self.assertEqual(client.return_value.models.generate_content.call_args.kwargs['model'], 'test-free-model')

    def test_budget_manifest_has_no_proxy_or_external_load_balancer(self):
        for gemini in (False, True):
            with tempfile.TemporaryDirectory() as out:
                command = [sys.executable, str(ROOT/'infra/render-budget.py'), '--project', 'test-project',
                           '--bucket', 'test-project-materials', '--tag', 'test-1', '--output', out]
                if gemini:
                    command += ['--gemini-model', 'test-free-model']
                subprocess.run(command, check=True, capture_output=True)
                app = json.loads((Path(out)/'app.yaml').read_text())['items']
                for service in (r for r in app if r['kind'] == 'Service'):
                    self.assertEqual(service['spec']['type'], 'ClusterIP')
                ai = next(r for r in app if r['kind'] == 'Deployment' and r['metadata']['name'] == 'ai')
                pod = ai['spec']['template']['spec']
                self.assertNotIn('initContainers', pod)
                env = {r['name']: r['value'] for r in pod['containers'][0]['env']}
                self.assertEqual(env['EMBEDDING_PROVIDER'], 'local')
                self.assertEqual(env['AI_PROVIDER'], 'gemini-api' if gemini else 'offline')
                self.assertNotIn('GCP_CHAT_MODEL', env)
                self.assertTrue(any(r['kind'] == 'PersistentVolumeClaim' for r in app))
                job = json.loads((Path(out)/'bootstrap.yaml').read_text())
                self.assertEqual(job['spec']['template']['metadata']['labels'], {'app': 'ai'})


if __name__ == '__main__':
    unittest.main()
