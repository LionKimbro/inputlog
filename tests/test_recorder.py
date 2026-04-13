from inputlog import recorder


def test_normalize_key_char_keeps_plain_letters():
    assert recorder._normalize_key_char("a") == "a"
    assert recorder._normalize_key_char("Z") == "z"


def test_normalize_key_char_converts_ctrl_letters():
    assert recorder._normalize_key_char("\x01") == "a"
    assert recorder._normalize_key_char("\x03") == "c"
    assert recorder._normalize_key_char("\x0f") == "o"
