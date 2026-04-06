import json
import time

from server.input.validator import InputValidator, ALLOWED_KEYS, MAX_MESSAGE_SIZE


class TestInputValidator:
    def test_valid_mouse_move(self):
        msg = json.dumps({"type": "mouse_move", "x": 0.5, "y": 0.5})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["type"] == "mouse_move"
        assert result["x"] == 0.5

    def test_valid_mouse_click(self):
        msg = json.dumps({"type": "mouse_click", "x": 0.1, "y": 0.9, "button": "left"})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["button"] == "left"

    def test_valid_key_press(self):
        msg = json.dumps({"type": "key_press", "key": "a"})
        result = InputValidator.validate(msg)
        assert result is not None

    def test_valid_key_combo(self):
        msg = json.dumps({"type": "key_combo", "keys": ["ctrl", "c"]})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["keys"] == ["ctrl", "c"]

    def test_valid_ping(self):
        msg = json.dumps({"type": "ping"})
        result = InputValidator.validate(msg)
        assert result is not None

    def test_valid_mouse_scroll(self):
        msg = json.dumps({"type": "mouse_scroll", "x": 0.5, "y": 0.5, "dx": 0, "dy": -3})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["dy"] == -3

    def test_invalid_json(self):
        assert InputValidator.validate("not json{{{") is None

    def test_non_dict_json(self):
        assert InputValidator.validate("[1,2,3]") is None

    def test_unknown_type(self):
        msg = json.dumps({"type": "execute_shell"})
        assert InputValidator.validate(msg) is None

    def test_missing_type(self):
        msg = json.dumps({"x": 0.5, "y": 0.5})
        assert InputValidator.validate(msg) is None

    def test_coords_out_of_range_clamped(self):
        msg = json.dumps({"type": "mouse_move", "x": 2.0, "y": -1.0})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["x"] == 1.0
        assert result["y"] == 0.0

    def test_coords_non_numeric(self):
        msg = json.dumps({"type": "mouse_move", "x": "abc", "y": 0.5})
        assert InputValidator.validate(msg) is None

    def test_invalid_button(self):
        msg = json.dumps({"type": "mouse_click", "x": 0.5, "y": 0.5, "button": "super"})
        assert InputValidator.validate(msg) is None

    def test_key_not_in_whitelist(self):
        msg = json.dumps({"type": "key_press", "key": "nonexistent_key"})
        assert InputValidator.validate(msg) is None

    def test_key_combo_invalid_key(self):
        msg = json.dumps({"type": "key_combo", "keys": ["ctrl", "🔥"]})
        assert InputValidator.validate(msg) is None

    def test_key_combo_empty_list(self):
        msg = json.dumps({"type": "key_combo", "keys": []})
        assert InputValidator.validate(msg) is None

    def test_oversized_message(self):
        msg = json.dumps({"type": "ping", "data": "x" * (MAX_MESSAGE_SIZE + 1)})
        assert InputValidator.validate(msg) is None

    def test_oversized_bytes(self):
        data = b"x" * (MAX_MESSAGE_SIZE + 1)
        assert InputValidator.validate(data) is None

    def test_invalid_utf8_bytes(self):
        assert InputValidator.validate(b"\xff\xfe") is None

    def test_timestamp_accepted(self):
        msg = json.dumps({"type": "ping", "timestamp": time.time()})
        assert InputValidator.validate(msg) is not None

    def test_timestamp_old_still_accepted(self):
        msg = json.dumps({"type": "ping", "timestamp": time.time() - 60})
        result = InputValidator.validate(msg)
        assert result is not None, "Timestamps should not cause rejection (LAN clock skew tolerance)"

    def test_valid_get_monitors(self):
        msg = json.dumps({"type": "get_monitors"})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["type"] == "get_monitors"

    def test_valid_set_monitor(self):
        msg = json.dumps({"type": "set_monitor", "index": 2})
        result = InputValidator.validate(msg)
        assert result is not None
        assert result["index"] == 2

    def test_set_monitor_invalid_index(self):
        assert InputValidator.validate(json.dumps({"type": "set_monitor", "index": 0})) is None
        assert InputValidator.validate(json.dumps({"type": "set_monitor", "index": -1})) is None
        assert InputValidator.validate(json.dumps({"type": "set_monitor", "index": "abc"})) is None
        assert InputValidator.validate(json.dumps({"type": "set_monitor"})) is None

    def test_all_allowed_keys_accepted(self):
        for key in list(ALLOWED_KEYS)[:20]:
            msg = json.dumps({"type": "key_press", "key": key})
            assert InputValidator.validate(msg) is not None, f"Key '{key}' should be allowed"


class TestRateLimit:
    def test_within_rate_limit(self):
        v = InputValidator()
        for _ in range(50):
            assert v.check_rate("client1") is True

    def test_exceeds_rate_limit(self):
        v = InputValidator()
        for _ in range(100):
            v.check_rate("client1")
        assert v.check_rate("client1") is False

    def test_different_clients_independent(self):
        v = InputValidator()
        for _ in range(100):
            v.check_rate("client1")
        assert v.check_rate("client1") is False
        assert v.check_rate("client2") is True

    def test_remove_client_clears_rate(self):
        v = InputValidator()
        for _ in range(100):
            v.check_rate("client1")
        v.remove_client("client1")
        assert v.check_rate("client1") is True


class TestFuzzValidation:
    """Fuzz-like tests ensuring random/malicious data doesn't crash."""

    def test_random_bytes(self):
        import os
        for _ in range(50):
            data = os.urandom(64)
            result = InputValidator.validate(data)
            assert result is None

    def test_nested_json(self):
        msg = json.dumps({"type": "key_press", "key": {"nested": True}})
        assert InputValidator.validate(msg) is None

    def test_numeric_type(self):
        msg = json.dumps({"type": 42})
        assert InputValidator.validate(msg) is None

    def test_null_values(self):
        msg = json.dumps({"type": "mouse_move", "x": None, "y": None})
        assert InputValidator.validate(msg) is None
