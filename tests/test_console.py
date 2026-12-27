from audiolab import console


def test_quick_edit_bit_is_cleared_and_others_kept():
    mode = 0x01F7  # typical Windows default, QuickEdit on
    new = console.without_quick_edit(mode)
    assert not new & console.ENABLE_QUICK_EDIT_MODE
    assert new & console.ENABLE_EXTENDED_FLAGS
    assert new | console.ENABLE_QUICK_EDIT_MODE == mode


def test_disable_never_raises_without_a_console():
    assert console.disable_quick_edit() in (True, False)
