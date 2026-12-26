"""Drive the scheduler synchronously without a display or plugin process."""
import unittest
from unittest.mock import MagicMock, patch

from refresh_task import RefreshTask


class RefreshWriteTests(unittest.TestCase):
    def run_ticks(self, names, fail_first=False, manual=False):
        config = MagicMock()
        manager = config.get_playlist_manager.return_value
        task = RefreshTask(config, MagicMock())
        task._get_current_datetime = MagicMock()
        task.condition = MagicMock()
        task.running = True
        ticks = iter(names)

        def wake(**kwargs):
            try:
                manager.determine_active_playlist.return_value = next(ticks)
            except StopIteration:
                task.running = False
            if manual:
                action = MagicMock()
                action.get_refresh_info.return_value = {"refresh_type": "Manual Update", "plugin_id": "fake"}
                task.manual_update_request = action

        task.condition.wait.side_effect = wake
        if fail_first:
            config.write_config.side_effect = [OSError("synthetic write error"), None]
        with patch('refresh_task.get_plugin_instance'), patch('refresh_task.compute_image_hash'), \
                patch('refresh_task.logging.exception') as errors:
            task._run()
        self.assertEqual(errors.call_count, int(fail_first))
        return config.write_config.call_count

    def test_idle_ticks_and_playlist_transitions(self):
        playlist = MagicMock()
        playlist.name = "empty"
        playlist.plugins = []
        self.assertEqual(self.run_ticks([None] * 60), 1)
        self.assertEqual(self.run_ticks([None, playlist, playlist, None, None]), 3)

    def test_retries_failed_write_and_saves_every_manual_refresh(self):
        self.assertEqual(self.run_ticks([None] * 3, fail_first=True), 2)
        self.assertEqual(self.run_ticks([None] * 3, manual=True), 3)
