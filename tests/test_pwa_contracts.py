import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = {"app": "ClassInk App", "prime": "PrimeInk", "suivi": "ClassInk Suivi", "manager": "ClassInk Manager"}
PRIVATE_APPS = {"suivi", "manager"}

class PWAContractTests(unittest.TestCase):
    def test_each_application_has_an_independent_installable_manifest(self):
        for folder, title in APPS.items():
            with self.subTest(app=folder):
                manifest = json.loads((ROOT / folder / "manifest.webmanifest").read_text(encoding="utf-8"))
                self.assertEqual(manifest["name"], title)
                self.assertEqual(manifest["start_url"], "./")
                self.assertEqual(manifest["scope"], "./")
                self.assertEqual(manifest["display"], "standalone")
                self.assertTrue(manifest["icons"])
                self.assertEqual(manifest["icons"][0]["type"], "image/svg+xml")
                self.assertEqual(manifest["icons"][0]["sizes"], "any")
                self.assertTrue(any(icon.get("sizes") == "192x192" and icon.get("type") == "image/png" for icon in manifest["icons"]))
                self.assertTrue(any(icon.get("sizes") == "512x512" and icon.get("type") == "image/png" for icon in manifest["icons"]))
                for filename in ("pwa-icon.svg", "offline.html", "sw.js", "pwa.js"):
                    self.assertTrue((ROOT / folder / filename).is_file(), f"{folder}/{filename} missing")

    def test_each_application_registers_only_its_own_service_worker_scope(self):
        for folder in APPS:
            with self.subTest(app=folder):
                html = (ROOT / folder / "index.html").read_text(encoding="utf-8")
                self.assertIn('rel="manifest" href="./manifest.webmanifest"', html)
                self.assertIn('src="./pwa.js', html)
                script = (ROOT / folder / "pwa.js").read_text(encoding="utf-8")
                self.assertIn('new URL("sw.js", base)', script)
                self.assertIn('scope: base.pathname', script)
                worker = (ROOT / folder / "sw.js").read_text(encoding="utf-8")
                self.assertIn('new URL("./", self.location.href)', worker)
                self.assertIn('url.pathname.startsWith("/api/")', worker)

    def test_private_apps_never_cache_runtime_school_data(self):
        for folder in PRIVATE_APPS:
            with self.subTest(app=folder):
                worker = (ROOT / folder / "sw.js").read_text(encoding="utf-8")
                self.assertIn('fetch(request, { cache: "no-store" })', worker)
                self.assertIn('cache.addAll(STATIC_ASSETS)', worker)
                self.assertNotIn("cache.put(", worker)
                self.assertIn("cache.match(OFFLINE_URL)", worker)
                offline = (ROOT / folder / "offline.html").read_text(encoding="utf-8").lower()
                self.assertIn("connexion internet", offline)
                self.assertIn("aucune donnée scolaire", offline)

    def test_offline_first_apps_fall_back_to_their_cached_application_shell(self):
        for folder in {"app", "prime"}:
            with self.subTest(app=folder):
                worker = (ROOT / folder / "sw.js").read_text(encoding="utf-8")
                self.assertIn("cache.put(SHELL_URL", worker)
                self.assertIn("cache.match(SHELL_URL)", worker)
                self.assertIn("cache.match(INDEX_URL)", worker)

    def test_service_worker_and_install_script_have_valid_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js absent : contrôle de syntaxe PWA ignoré.")
        for folder in APPS:
            for filename in ("sw.js", "pwa.js"):
                with self.subTest(app=folder, file=filename):
                    result = subprocess.run([node, "--check", str(ROOT / folder / filename)], capture_output=True, text=True, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr)

if __name__ == "__main__":
    unittest.main()
