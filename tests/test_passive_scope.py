# SPDX-License-Identifier: MIT
"""Static check: comments about future control do not alter passive behavior."""
from pathlib import Path
import re
import unittest
ROOT = Path(__file__).resolve().parents[1]
class PassiveScope(unittest.TestCase):
    def test_only_receive_and_publish(self):
        code = (ROOT / 'components/gaszu_rs485_reader/reader.h').read_text()
        code = re.sub(r'/\*.*?\*/|//[^\n]*', '', code, flags=re.S)
        self.assertIn('read_byte(&byte)', code)
        self.assertNotRegex(code, r'\b(?:write_byte|write_array|write_str|subscribe|subscribe_json)\s*\(')
        self.assertNotIn('gaszu_independent_controller', code)
    def test_yaml_rx_only(self):
        for path in ('examples/waveshare-native.yaml', 'gaszu-rs485-mqtt-bridge.yaml'):
            self.check_receive_only_yaml(path)
    def check_receive_only_yaml(self, path):
        text = (ROOT / path).read_text()
        active = '\n'.join(line.split('#', 1)[0] for line in text.splitlines())
        self.assertRegex(active, r'(?m)^\s*rx_pin:\s*GPIO18\s*$')
        self.assertNotRegex(active, r'(?m)^\s*(tx_pin|flow_control_pin|gaszu_independent_controller|command_topic)\s*:')
        self.assertIn('output.turn_off: rs485_de', active)
        self.assertIn('pin: GPIO21', active)
        if path == 'gaszu-rs485-mqtt-bridge.yaml':
            self.assertIn('url: https://github.com/gaszu/jk-bms-rs485-mqtt-bridge', active)
            self.assertIn('ref: f0653a0e27cdf94d9383984bc0ea234ad28d5cc3', active)
            self.assertIn('path: components', active)
            self.assertIn('refresh: never', active)
            self.assertIn('charge_stage_profile: disabled', active)
            self.assertIn('entity_id_prefix: jkbms', active)
            self.assertNotRegex(active, r'(?m)^\s*(static_ip|use_address|gateway|subnet)\s*:')
if __name__ == '__main__':
    unittest.main()
