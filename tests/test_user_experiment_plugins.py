import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from core.plugin_manager import (
    _migrate_legacy_bundled_plugins, _seed_plugins,
    _update_versioned_bundled_plugins,
    export_experiment_plugin, import_experiment_plugin,
    load_experiment_plugins,
)


class TestUserExperimentPlugins(unittest.TestCase):
    def test_newer_bundled_device_updates_old_copy_and_keeps_backup(self):
        with TemporaryDirectory() as source_directory, TemporaryDirectory() as destination_directory:
            source = Path(source_directory)
            destination = Path(destination_directory)
            source_plugin = source / "devices" / "camera"
            target_plugin = destination / "devices" / "camera"
            source_plugin.mkdir(parents=True)
            target_plugin.mkdir(parents=True)
            (source_plugin / "plugin.json").write_text(
                json.dumps({"id": "camera", "bundled_version": 1}),
                encoding="utf-8",
            )
            (target_plugin / "plugin.json").write_text(
                json.dumps({"id": "camera"}), encoding="utf-8"
            )
            (source_plugin / "panel.py").write_text("new", encoding="utf-8")
            (target_plugin / "panel.py").write_text("old", encoding="utf-8")

            _update_versioned_bundled_plugins(source, destination)

            self.assertEqual(
                (target_plugin / "panel.py").read_text(encoding="utf-8"), "new"
            )
            self.assertEqual(
                (target_plugin / "panel.py.bundled-v0.backup").read_text(
                    encoding="utf-8"
                ),
                "old",
            )

    def test_newer_bundled_plugin_updates_old_copy_and_keeps_backup(self):
        with TemporaryDirectory() as source_directory, TemporaryDirectory() as destination_directory:
            source = Path(source_directory)
            destination = Path(destination_directory)
            source_plugin = source / "experiments" / "sample"
            target_plugin = destination / "experiments" / "sample"
            source_plugin.mkdir(parents=True)
            target_plugin.mkdir(parents=True)
            (source_plugin / "plugin.json").write_text(
                json.dumps({"id": "sample", "bundled_version": 2}),
                encoding="utf-8",
            )
            (target_plugin / "plugin.json").write_text(
                json.dumps({"id": "sample", "bundled_version": 1}),
                encoding="utf-8",
            )
            (source_plugin / "panel.py").write_text("new", encoding="utf-8")
            (target_plugin / "panel.py").write_text("old", encoding="utf-8")

            _update_versioned_bundled_plugins(source, destination)

            self.assertEqual(
                (target_plugin / "panel.py").read_text(encoding="utf-8"), "new"
            )
            self.assertEqual(
                (target_plugin / "panel.py.bundled-v1.backup").read_text(
                    encoding="utf-8"
                ),
                "old",
            )

    def test_obsolete_ctvideo_panel_is_backed_up_and_migrated(self):
        with TemporaryDirectory() as source_directory, TemporaryDirectory() as destination_directory:
            source = Path(source_directory)
            destination = Path(destination_directory)
            relative = Path("devices/ctvideo_3m/panel.py")
            (source / relative).parent.mkdir(parents=True)
            (destination / relative).parent.mkdir(parents=True)
            (source / relative).write_text("latest CTvideo panel\n", encoding="utf-8")
            legacy = "from gui.panel_ctvideo import CTVideoView\n"
            (destination / relative).write_text(legacy, encoding="utf-8")

            _migrate_legacy_bundled_plugins(source, destination)

            self.assertEqual(
                (destination / relative).read_text(encoding="utf-8"),
                "latest CTvideo panel\n",
            )
            self.assertEqual(
                (destination / relative).with_suffix(".py.legacy-backup").read_text(
                    encoding="utf-8"
                ),
                legacy,
            )

    def test_obsolete_heating_panel_is_backed_up_and_migrated(self):
        with TemporaryDirectory() as source_directory, TemporaryDirectory() as destination_directory:
            source = Path(source_directory)
            destination = Path(destination_directory)
            relative = Path("experiments/heating_control/panel.py")
            (source / relative).parent.mkdir(parents=True)
            (destination / relative).parent.mkdir(parents=True)
            (source / relative).write_text("latest panel\n", encoding="utf-8")
            legacy = "from gui.panel_ctvideo import CTVideoView\n"
            (destination / relative).write_text(legacy, encoding="utf-8")

            _migrate_legacy_bundled_plugins(source, destination)

            self.assertEqual(
                (destination / relative).read_text(encoding="utf-8"),
                "latest panel\n",
            )
            self.assertEqual(
                (destination / relative).with_suffix(".py.legacy-backup").read_text(
                    encoding="utf-8"
                ),
                legacy,
            )

    @staticmethod
    def _write_portable_plugin(root, plugin_id="portable"):
        plugin_dir = root / plugin_id
        plugin_dir.mkdir(parents=True)
        (plugin_dir / "plugin.json").write_text(json.dumps({
            "id": plugin_id,
            "type": "experiment",
            "entrypoint": "plugin.py:plugin",
            "enabled": True,
        }), encoding="utf-8")
        (plugin_dir / "plugin.py").write_text(
            "from core.plugin_manager import ExperimentPlugin\n"
            f"plugin = ExperimentPlugin(experiment_id={plugin_id!r}, "
            "display_name='Portable')\n",
            encoding="utf-8",
        )
        return plugin_dir

    def test_plugin_export_and_import_round_trip(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._write_portable_plugin(root / "source")
            archive = export_experiment_plugin(source, root / "portable.uosplugin")
            destination = import_experiment_plugin(
                archive, root / "installed" / "experiments"
            )

            self.assertEqual(destination.name, "portable")
            self.assertEqual(
                (destination / "plugin.py").read_text(encoding="utf-8"),
                (source / "plugin.py").read_text(encoding="utf-8"),
            )
            self.assertIn("portable", load_experiment_plugins(root / "installed"))

    def test_plugin_import_requires_explicit_replace(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._write_portable_plugin(root / "source")
            archive = export_experiment_plugin(source, root / "portable.uosplugin")
            import_experiment_plugin(archive, root / "installed")
            with self.assertRaises(FileExistsError):
                import_experiment_plugin(archive, root / "installed")

    def test_packaged_plugins_are_seeded_without_overwriting_user_edits(self):
        with TemporaryDirectory() as source_directory, TemporaryDirectory() as destination_directory:
            source = Path(source_directory)
            destination = Path(destination_directory)
            plugin_source = source / "experiments" / "sample"
            plugin_source.mkdir(parents=True)
            (plugin_source / "plugin.py").write_text("packaged", encoding="utf-8")
            plugin_target = destination / "experiments" / "sample"
            plugin_target.mkdir(parents=True)
            (plugin_target / "plugin.py").write_text("user edit", encoding="utf-8")
            (plugin_source / "plugin.json").write_text("{}", encoding="utf-8")

            _seed_plugins(source, destination)

            self.assertEqual(
                (plugin_target / "plugin.py").read_text(encoding="utf-8"),
                "user edit",
            )
            self.assertTrue((plugin_target / "plugin.json").is_file())

    def test_repository_user_experiments_are_discovered(self):
        plugins = load_experiment_plugins()

        self.assertIn("line_profile", plugins)
        self.assertNotIn("temperature_sweep", plugins)
        self.assertNotIn("iv_sweep", plugins)

    def test_local_heating_control_commands(self):
        from tests.plugin_support import require_plugin

        require_plugin("experiments/heating_control")
        plugins = load_experiment_plugins()
        self.assertIn("heating_control", plugins)
        self.assertIsNotNone(plugins["heating_control"].panel_factory)
        commands = {
            command.key: command
            for command in plugins["heating_control"].sequence_commands
        }
        self.assertEqual(commands["ramp_to_setpoint"].unit, "°C")
        self.assertFalse(commands["stop_heating"].requires_value)

    def test_manifest_id_must_match_exported_plugin(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_dir = root / "experiments" / "wrong_id"
            plugin_dir.mkdir(parents=True)
            (plugin_dir / "plugin.json").write_text(json.dumps({
                "id": "wrong_id",
                "type": "experiment",
                "entrypoint": "plugin.py:plugin",
                "enabled": True,
            }), encoding="utf-8")
            (plugin_dir / "plugin.py").write_text(
                "from core.plugin_manager import ExperimentPlugin\n"
                "plugin = ExperimentPlugin(experiment_id='actual_id', display_name='Test')\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "does not match"):
                load_experiment_plugins(root)

            plugins = load_experiment_plugins(root, strict=False)
            self.assertNotIn("wrong_id", plugins)

    def test_uppercase_plugin_id_is_supported(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            plugin_dir = root / "experiments" / "My_Experiment2"
            plugin_dir.mkdir(parents=True)
            (plugin_dir / "plugin.json").write_text(json.dumps({
                "id": "My_Experiment2",
                "type": "experiment",
                "entrypoint": "plugin.py:plugin",
                "enabled": True,
            }), encoding="utf-8")
            (plugin_dir / "plugin.py").write_text(
                "from core.plugin_manager import ExperimentPlugin\n"
                "plugin = ExperimentPlugin(experiment_id='My_Experiment2', "
                "display_name='Test')\n",
                encoding="utf-8",
            )

            plugins = load_experiment_plugins(root)
            self.assertIn("My_Experiment2", plugins)


if __name__ == "__main__":
    unittest.main()
